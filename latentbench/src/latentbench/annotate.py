"""Annotation audit tools: draw a sample for a second annotator and compute
agreement with the primary labels."""
from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path

from .schema import FIELD_TYPES


def draw_audit_sheet(gold_path: Path, out_csv: Path, n: int = 150, seed: int = 0):
    rows = [json.loads(l) for l in gold_path.read_text().splitlines()]
    random.Random(seed).shuffle(rows)
    with out_csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "board", "label", "annotator2_type"])
        for i, r in enumerate(rows[:n]):
            w.writerow([i, r["board"], r["label"], ""])
    return out_csv


def cohen_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def agreement(gold_path: Path, sheet_csv: Path) -> dict:
    gold = {(r["board"], r["label"]): r["gold"]
            for r in map(json.loads, gold_path.read_text().splitlines())}
    a, b, bad = [], [], []
    for r in csv.DictReader(sheet_csv.open()):
        t = r["annotator2_type"].strip()
        if not t:
            continue
        if t not in FIELD_TYPES:
            bad.append(t)
            continue
        a.append(gold[(r["board"], r["label"])]); b.append(t)
    if not a:
        return {"n": 0}
    return {"n": len(a), "raw_agreement": sum(x == y for x, y in zip(a, b)) / len(a),
            "cohen_kappa": cohen_kappa(a, b), "invalid_labels": bad}
