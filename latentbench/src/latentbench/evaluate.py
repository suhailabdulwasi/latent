"""Company-grouped evaluation of autofill with certified abstention.

Per split: boards are partitioned into train / calibration / test. The
classifier is fit on train fields only, temperature is fit on out-of-fold train
logits, and the fill threshold is selected on calibration fields only. Harm is
measured on test boards the model never saw.

Harm (loss 1) for an autofilled field: the value the agent would write differs
from the value implied by the gold type under the same synthetic profile, which
includes filling a field whose gold type is human-only. Abstention has loss 0.
A prediction of a human-only type, or a type with no derivable value, abstains.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
from sklearn.model_selection import GroupKFold

from .data import Example
from .cluster_risk import (company_fractions, select_cluster_threshold,
                           select_cluster_planned, log_boundary_evidence)
from .models import TypeClassifier, SemanticClassifier, ece
from .profiles import sample_profiles
from .risk import company_sample_indices, select_company_threshold, select_mondrian, select_threshold
from .rules import predict as rule_predict
from .schema import FIELD_TYPES
from .values import derive

METHODS = ["rules_only", "lr_naive", "lr_rules_naive", "lr_ltt_global", "lr_rules_ltt_global", "lr_rules_ltt_mondrian", "lr_rules_company_ltt", "rules_company", "lr_company_naive", "lr_rules_company_naive", "lr_rules_company_calibrated_fixed", "lr_rules_company_cluster_ltt", "lr_rules_company_boundary_ltt", "lr_rules_company_planned_ltt", "lr_rules_company_train_planned_ltt", "lsa_fixed", "lsa_company_fixed", "lsa_company_cluster_ltt"]


def _oof_logits(train: list[Example], use_rules: bool, seed: int, factory=None):
    factory = factory or (lambda: TypeClassifier(use_rules))
    groups = [e.board for e in train]
    k = min(4, len(set(groups)))
    clf_ref = factory().fit(train)
    classes = clf_ref.classes_
    Z = np.full((len(train), len(classes)), -10.0)
    for tr, va in GroupKFold(k).split(train, groups=groups):
        m = factory().fit([train[i] for i in tr])
        z = m.logits([train[i] for i in va])
        for j, c in enumerate(m.classes_):
            Z[va, classes.index(c)] = z[:, j]
    return clf_ref, Z


def outcome(pred: str, gold: str, ex: Example, prof) -> tuple[bool, bool]:
    """(fills, harmful). Abstains when the predicted type is human-only or no value derives."""
    if pred is None or FIELD_TYPES.get(pred) == "human":
        return False, False
    v = derive(pred, prof, list(ex.options))
    if v is None:
        return False, False
    g = derive(gold, prof, list(ex.options)) if FIELD_TYPES[gold] != "human" else None
    return True, v != g


def split_boards(boards: list[str], rng: random.Random, fr=(0.55, 0.25, 0.20)):
    b = sorted(boards)
    rng.shuffle(b)
    n = len(b)
    a, c = int(fr[0] * n), int((fr[0] + fr[1]) * n)
    return set(b[:a]), set(b[a:c]), set(b[c:])


@dataclass
class SplitResult:
    rows: dict   # method -> dict(n_test, n_fill, n_harm, thr...)


def run_split(examples, scope: str, alpha: float, delta: float, seed: int, partitions=None):
    rng = random.Random(seed)
    boards = sorted({e.board for e in examples})
    trb, cab, teb = split_boards(boards, rng) if partitions is None else map(set, partitions)
    if not all((trb, cab, teb)) or trb & cab or trb & teb or cab & teb or trb | cab | teb != set(boards):
        raise ValueError("partitions must be nonempty, disjoint and exhaustive")
    train = [e for e in examples if e.board in trb]            # always standard + custom gold
    pool = (lambda e: e.source == "custom") if scope == "custom" else (lambda e: True)
    cal = [e for e in examples if e.board in cab and pool(e)]
    test = [e for e in examples if e.board in teb and pool(e)]
    if not cal or not test:
        raise ValueError("calibration and test must contain in-scope fields")
    profs = sample_profiles(len(cal) + len(test), seed)
    out = {}
    test_boards = [e.board for e in test]
    company_idx = company_sample_indices(test_boards, seed + 100000)

    def company_tally(mask, h):
        a, z = company_fractions(mask, h, test_boards)
        return dict(n=len(company_idx), fill=int(mask[company_idx].sum()),
                    harm=int(h[company_idx][mask[company_idx]].sum()),
                    company_coverage_sum=float(a.sum()), company_harm_sum=float(z.sum()))

    # tier 0 only
    rule_outcomes = [outcome(rule_predict(e.label, e.description, e.ftype, e.options), e.gold, e, p)
                     for e, p in zip(test, profs[len(cal):])]
    rule_fill, rule_harm = np.asarray(rule_outcomes, dtype=bool).T
    out["rules_only"] = dict(n=len(test), fill=int(rule_fill.sum()), harm=int(rule_harm.sum()))
    out["rules_company"] = company_tally(rule_fill, rule_harm)

    for use_rules, tag in ((False, "lr"), (True, "lr_rules")):
        ref, Z = _oof_logits(train, use_rules, seed)
        ref.fit_temperature(Z, [e.gold for e in train])
        # calibration data
        pc, sc = ref.predict(cal, calibrated=True)
        hc, ac, gc = [], [], []
        for e, p, pr in zip(cal, pc, profs[:len(cal)]):
            f, h = outcome(p, e.gold, e, pr)
            ac.append(f); hc.append(h); gc.append(FIELD_TYPES[p])
        ac, hc, sc, gc = map(np.array, (ac, hc, sc, gc))
        pt, st = ref.predict(test, calibrated=True)
        pt_raw, st_raw = ref.predict(test, calibrated=False)
        outs = [outcome(p, e.gold, e, pr) for e, p, pr in zip(test, pt, profs[len(cal):])]
        outs_raw = [outcome(p, e.gold, e, pr) for e, p, pr in zip(test, pt_raw, profs[len(cal):])]
        fillt = np.array([o[0] for o in outs]); hart = np.array([o[1] for o in outs])
        fillr = np.array([o[0] for o in outs_raw]); harr = np.array([o[1] for o in outs_raw])

        def tally(mask, h):
            return dict(n=len(test), fill=int(mask.sum()), harm=int(h[mask].sum()))

        out[f"{tag}_naive"] = tally(fillr & (st_raw >= 0.9), harr)
        out[f"{tag}_company_naive"] = company_tally(fillr & (st_raw >= 0.9), harr)
        sel = select_threshold(sc[ac], hc[ac], alpha, delta)
        out[f"{tag}_ltt_global"] = {**tally(fillt & (st >= sel.threshold), hart), "thr": sel.threshold}
        if use_rules:
            out["lr_rules_company_calibrated_fixed"] = company_tally(fillt & (st >= 0.9), hart)
            cs = select_company_threshold(sc, hc, ac, [e.board for e in cal], alpha, delta, seed + 200000)
            cm = fillt & (st >= cs.threshold)
            out["lr_rules_company_ltt"] = {**company_tally(cm, hart), "thr": cs.threshold, "certified": cs.certified}
            cluster = select_cluster_threshold(sc, hc, ac, [e.board for e in cal], alpha, delta)
            out["lr_rules_company_cluster_ltt"] = {**company_tally(fillt & (st >= cluster.threshold), hart),
                "thr": cluster.threshold, "certified": cluster.certified,
                "calibration_companies": cluster.n_companies, "calibration_log_evidence": cluster.log_evidence}
            # Select a small grid from out-of-fold TRAIN scores only. This
            # cannot spend calibration evidence choosing the candidate grid.
            from scipy.special import softmax
            train_conf = softmax(Z / ref.T, axis=1).max(axis=1)
            train_grid = sorted(set(np.quantile(train_conf, [.5, .8, .95]).tolist()), reverse=True)
            variants = {
                "lr_rules_company_boundary_ltt": select_cluster_threshold(sc, hc, ac, [e.board for e in cal], alpha, delta, evidence_fn=log_boundary_evidence),
                "lr_rules_company_planned_ltt": select_cluster_planned(sc, hc, ac, [e.board for e in cal], alpha, delta, grid=[.95, .8, .6, .4]),
                "lr_rules_company_train_planned_ltt": select_cluster_planned(sc, hc, ac, [e.board for e in cal], alpha, delta, grid=train_grid),
            }
            for name, selection in variants.items():
                out[name] = {**company_tally(fillt & (st >= selection.threshold), hart),
                             "thr": selection.threshold, "certified": selection.certified,
                             "calibration_companies": selection.n_companies,
                             "calibration_log_evidence": selection.log_evidence}
            gt = np.array([FIELD_TYPES[p] for p in pt])
            ms = select_mondrian(sc[ac], hc[ac], gc[ac], alpha, delta)
            m = np.zeros(len(test), bool)
            for g, s in ms.items():
                m |= fillt & (gt == g) & (st >= s.threshold)
            out["lr_rules_ltt_mondrian"] = {**tally(m, hart), "thr": {g: s.threshold for g, s in ms.items()}}
            correct = np.array([p == e.gold for p, e in zip(pt, test)])
            correct_raw = np.array([p == e.gold for p, e in zip(pt_raw, test)])
            out["_calib"] = dict(ece_cal=ece(st, correct), ece_raw=ece(st_raw, correct_raw),
                                 T=ref.T, acc=float(correct.mean()), n=len(test),
                                 scores=st.tolist(), fills=fillt.tolist(), harms=hart.tolist())
    # Same partitions, profiles and company sampling as the lexical baselines.
    semantic, z = _oof_logits(train, False, seed, factory=SemanticClassifier)
    semantic.fit_temperature(z, [e.gold for e in train])
    pc, sc = semantic.predict(cal)
    pt, st = semantic.predict(test)
    ac, hc = np.asarray([outcome(p, e.gold, e, pr)
                        for e, p, pr in zip(cal, pc, profs[:len(cal)])], bool).T
    at, ht = np.asarray([outcome(p, e.gold, e, pr)
                        for e, p, pr in zip(test, pt, profs[len(cal):])], bool).T
    fixed = at & (st >= .9)
    out["lsa_fixed"] = dict(n=len(test), fill=int(fixed.sum()), harm=int(ht[fixed].sum()))
    out["lsa_company_fixed"] = company_tally(fixed, ht)
    sel = select_cluster_threshold(sc, hc, ac, [e.board for e in cal], alpha, delta)
    out["lsa_company_cluster_ltt"] = {**company_tally(at & (st >= sel.threshold), ht),
                                      "thr": sel.threshold, "certified": sel.certified}
    return out


def _job(a):
    return run_split(*a)


def run(examples, scope="custom", alpha=0.10, delta=0.10, n_splits=30, seed=0, boot=2000, jobs=1, partitions=None):
    if n_splits < 1 or (partitions is not None and n_splits != 1):
        raise ValueError("fixed partitions require exactly one split")
    args = [(examples, scope, alpha, delta, seed + i, partitions) for i in range(n_splits)]
    if jobs > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(jobs) as ex:
            per = list(ex.map(_job, args))
    else:
        per = [_job(a) for a in args]
    summary = {}
    for m in METHODS:
        fill = np.array([p[m]["fill"] for p in per]); harm = np.array([p[m]["harm"] for p in per])
        n = np.array([p[m]["n"] for p in per])
        cov = fill / n
        per_split_risk = harm[fill > 0] / fill[fill > 0]
        def quantiles(x):
            return np.percentile(x, [10, 50, 90]).tolist() if len(x) else None
        summary[m] = dict(
            coverage=float(fill.sum() / n.sum()), coverage_split_quantiles=quantiles(cov),
            harmful_fill_rate=float(harm.sum() / fill.sum()) if fill.sum() else None,
            harm_split_quantiles=quantiles(per_split_risk),
            fills=int(fill.sum()), harms=int(harm.sum()),
            nonempty_splits_with_realised_risk_above_alpha=float((per_split_risk > alpha).mean()) if len(per_split_risk) else None,
            splits_with_no_fills=int((fill == 0).sum()))
        if "company_coverage_sum" in per[0][m]:
            a = sum(p[m]["company_coverage_sum"] for p in per)
            z = sum(p[m]["company_harm_sum"] for p in per)
            summary[m]["all_fields_company_weighted_coverage"] = a / int(n.sum())
            summary[m]["all_fields_company_weighted_risk"] = z / a if a else None
        if "certified" in per[0][m]:
            summary[m]["certified_splits"] = sum(int(p[m]["certified"]) for p in per)
    cal = [p["_calib"] for p in per]
    summary["calibration"] = dict(ece_raw=float(np.mean([c["ece_raw"] for c in cal])),
                                  ece_calibrated=float(np.mean([c["ece_cal"] for c in cal])),
                                  mean_T=float(np.mean([c["T"] for c in cal])),
                                  type_accuracy=float(np.mean([c["acc"] for c in cal])))
    # risk-coverage curve on pooled calibrated test scores (fills only)
    s = np.concatenate([np.array(c["scores"])[np.array(c["fills"], bool)] for c in cal])
    h = np.concatenate([np.array(c["harms"])[np.array(c["fills"], bool)] for c in cal])
    ntot = sum(c["n"] for c in cal)
    curve = []
    for t in np.linspace(0.3, 0.999, 40):
        m = s >= t
        curve.append([float(t), float(m.sum() / ntot), float(h[m].mean()) if m.any() else None])
    summary["risk_coverage"] = curve
    summary["config"] = dict(scope=scope, alpha=alpha, delta=delta, n_splits=n_splits, seed=seed,
                             n_examples=len(examples), n_boards=len({e.board for e in examples}),
                             uncertainty="descriptive split quantiles, not confidence intervals; overlapping splits",
                             company_ltt_estimand="one uniform field per uniformly sampled company; methods with company in the name share this estimand; all-fields company-weighted summaries use exact within-company fractions",
                             fixed_partitions=partitions is not None)
    return summary
