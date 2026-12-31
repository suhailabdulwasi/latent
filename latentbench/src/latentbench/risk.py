"""Risk control for abstention: certify a bound on harmful autofills.

Setting: each field gets a confidence score. The agent autofills when the score
is at least a threshold t. Harm is a 0/1 loss. We want the harmful-fill rate
among autofilled fields (selective risk) to be at most alpha.

Method: Learn-then-Test (Angelopoulos et al.) with fixed-sequence testing. For
a fixed, data-independent grid of thresholds ordered from strictest to loosest,
test H_t: risk(t) > alpha using an exact binomial (Clopper-Pearson) upper bound
at level delta on the accepted calibration points. Stop at the first threshold
that fails; return the last passing one. With probability >= 1 - delta over the
calibration sample, the selected threshold has true selective risk <= alpha,
provided accepted calibration outcomes have the required binomial sampling law.
Company grouping prevents train/test leakage but does not establish independent
fields within companies. Field-level certificates are exploratory. See
select_company_threshold for a company-balanced alternative.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import beta


def clopper_pearson_upper(k: int, n: int, delta: float) -> float:
    """One-sided (1 - delta) upper confidence bound on a binomial proportion."""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta.ppf(1 - delta, k + 1, n - k))


def clopper_pearson_interval(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return lo, hi


def min_n_to_certify(alpha: float, delta: float) -> int:
    """Smallest n accepted points that can certify risk <= alpha with zero
    observed harms: (1 - alpha)^n <= delta."""
    return math.ceil(math.log(delta) / math.log(1 - alpha))


def default_grid(start: float = 0.90, stop: float = 0.30, step: float = 0.01) -> np.ndarray:
    """Fixed thresholds, strictest first. The start is fixed in advance, not
    chosen from data, which keeps fixed-sequence testing valid."""
    return np.round(np.arange(start, stop - 1e-9, -step), 4)


@dataclass
class Selection:
    threshold: float          # inf means abstain on everything
    n_accepted: int
    n_harm: int
    upper_bound: float
    certified: bool


def select_threshold(scores, harm, alpha: float, delta: float, grid=None) -> Selection:
    """Fixed-sequence LTT over a threshold grid. scores/harm are calibration
    arrays for fields that the agent could fill (non human-only, value derivable)."""
    if not (0 < alpha < 1 and 0 < delta < 1):
        raise ValueError("alpha and delta must be in (0, 1)")
    scores = np.asarray(scores, float)
    harm = np.asarray(harm)
    grid = default_grid() if grid is None else np.asarray(grid, float)
    if scores.ndim != 1 or harm.shape != scores.shape or not np.isin(harm, [0, 1]).all():
        raise ValueError("scores and binary harms must be aligned vectors")
    if not np.isfinite(scores).all() or np.any((scores < 0) | (scores > 1)):
        raise ValueError("scores must be finite probabilities")
    if grid.ndim != 1 or not len(grid) or not np.isfinite(grid).all() or np.any((grid < 0) | (grid > 1)) or np.any(np.diff(grid) >= 0):
        raise ValueError("grid must be a fixed strictly decreasing probability vector")
    best = Selection(math.inf, 0, 0, 1.0, False)
    for t in grid:
        m = scores >= t
        n = int(m.sum())
        k = int(harm[m].sum())
        ub = clopper_pearson_upper(k, n, delta)
        if ub > alpha:
            break                 # first failure ends the sequence (also if n is too small)
        best = Selection(float(t), n, k, ub, True)
    return best


def select_mondrian(scores, harm, groups, alpha: float, delta: float, grid=None) -> dict:
    """One threshold per group (for example sensitivity class). Each group is
    certified at delta / number_of_groups; the union bound controls the
    family-wise failure probability at delta (under the binomial assumptions)."""
    scores, harm, groups = np.asarray(scores, float), np.asarray(harm, int), np.asarray(groups)
    unique = sorted(set(groups.tolist()))
    if not unique:
        return {}
    return {g: select_threshold(scores[groups == g], harm[groups == g], alpha, delta / len(unique), grid)
            for g in unique}


def company_sample_indices(boards, seed: int = 0) -> np.ndarray:
    """Choose one uniform field per company, before inspecting score or harm.

    Input must contain ALL in-scope fields, including those the agent cannot
    fill. This defines a company-uniform, then field-uniform target population.
    The random seed must be fixed before inspecting results.
    """
    boards = np.asarray(boards)
    if boards.ndim != 1:
        raise ValueError("boards must be a vector")
    rng = np.random.default_rng(seed)
    return np.array([rng.choice(np.flatnonzero(boards == b))
                     for b in sorted(set(boards.tolist()))], dtype=int)


def select_company_threshold(scores, harm, eligible, boards, alpha: float,
                             delta: float, seed: int = 0, grid=None) -> Selection:
    """Fixed-sequence LTT using at most one random field per company.

    Assumes independently and identically sampled companies, with a uniform
    field drawn within each company and independently sampled profiles. Under
    these assumptions accepted outcomes are binomial conditional on their
    count. The guarantee concerns selective risk for that sampling design,
    NOT the field-volume-weighted risk or an arbitrary future company.
    A convenience sample does not by itself establish these assumptions.
    """
    scores, harm, eligible, boards = map(np.asarray, (scores, harm, eligible, boards))
    if any(a.ndim != 1 or a.shape != scores.shape for a in (scores, harm, eligible, boards)):
        raise ValueError("all inputs must be aligned vectors")
    if not np.isin(eligible, [0, 1]).all():
        raise ValueError("eligible must be binary")
    idx = company_sample_indices(boards, seed)
    idx = idx[eligible[idx].astype(bool)]
    return select_threshold(scores[idx], harm[idx], alpha, delta, grid)
