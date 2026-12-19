"""Freeze an evaluation partition before looking at model results.

A manifest is a reproducibility contract, not proof of a blind holdout.
For confirmatory work use newly collected, independently labeled boards.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict
from pathlib import Path


def dataset_digest(examples):
    rows = sorted(json.dumps(asdict(e), sort_keys=True, ensure_ascii=False)
                  for e in examples)
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()


def make_manifest(examples, seed=20261219):
    boards = sorted({e.board for e in examples})
    if len(boards) < 6:
        raise ValueError("at least six companies required")
    random.Random(seed).shuffle(boards)
    n = len(boards)
    a, b = int(.55*n), int(.80*n)
    return dict(version=1, seed=seed, dataset_sha256=dataset_digest(examples),
                train=sorted(boards[:a]), calibration=sorted(boards[a:b]),
                test=sorted(boards[b:]),
                status="exploratory: previously exposed dataset is not a blind holdout")


def validate_manifest(examples, manifest):
    if manifest.get("version") != 1:
        raise ValueError("unsupported manifest version")
    if manifest.get("dataset_sha256") != dataset_digest(examples):
        raise ValueError("dataset differs from frozen manifest")
    parts = [manifest[k] for k in ("train", "calibration", "test")]
    sets = list(map(set, parts))
    if any(not p or len(p) != len(s) for p, s in zip(parts, sets)):
        raise ValueError("empty or duplicated partition")
    a,b,c = sets
    if a & b or a & c or b & c or a | b | c != {e.board for e in examples}:
        raise ValueError("partitions overlap or fail to cover dataset")
    return parts


def write_manifest(path: Path, manifest):
    # Exclusive creation prevents accidental replacement.
    with path.open("x") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")
