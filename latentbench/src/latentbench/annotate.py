"""Annotation audit tools: draw a sample for a second annotator and compute
agreement with the primary labels."""
from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path

from .schema import FIELD_TYPES
from .data import field_identity, load_gold


def draw_audit_sheet(gold_path: Path, out_csv: Path, n: int = 150, seed: int = 0, records=None):
    if n <= 0:
        raise ValueError("sample size must be positive")
    load_gold(gold_path)
    rows = [json.loads(l) for l in gold_path.read_text().splitlines()]
    context = {field_identity(r, i): f for r in (records or []) for i, f in enumerate(r["fields"])}
    if records is not None:
        rows = [r for r in rows if (r["board"], r["form_hash"], r["fi"]) in context]
    random.Random(seed).shuffle(rows)
    with out_csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "board", "form_hash", "fi", "label", "description", "widget", "options_json", "required", "annotator2_type", "notes"])
        for i, r in enumerate(rows[:n]):
            c = context.get((r["board"], r["form_hash"], r["fi"]), {})
            w.writerow([i, r["board"], r["form_hash"], r["fi"], c.get("label", r["label"]),
                        c.get("description", ""), c.get("type", ""), json.dumps(c.get("options", [])),
                        c.get("required", ""), "", ""])
    return out_csv


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if n == 0 or n != len(b):
        raise ValueError("nonempty aligned annotations required")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def agreement(gold_path: Path, sheet_csv: Path) -> dict:
    gold = load_gold(gold_path)
    a, b, bad = [], [], []
    disagreements = []
    seen = set()
    for r in csv.DictReader(sheet_csv.open()):
        t = r["annotator2_type"].strip()
        if not t:
            continue
        if t not in FIELD_TYPES:
            bad.append(t)
            continue
        key = (r["board"], r["form_hash"], int(r["fi"]))
        if key in seen:
            raise ValueError(f"duplicate audit identity: {key}")
        seen.add(key)
        a.append(gold[key]); b.append(t)
        if gold[key] != t:
            disagreements.append(dict(board=key[0], form_hash=key[1], fi=key[2], primary=gold[key], secondary=t))
    if not a:
        return {"n": 0, "invalid_labels": bad}
    return {"n": len(a), "raw_agreement": sum(x == y for x, y in zip(a, b)) / len(a),
            "cohen_kappa": cohen_kappa(a, b), "invalid_labels": bad,
            "disagreements": disagreements}
