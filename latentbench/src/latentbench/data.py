"""Dataset construction: snapshot fields joined with gold types.

Standard Greenhouse fields get their gold type from the documented `api_name`.
Custom fields (question_<id> and demographic ids) get gold from the annotation
file `data/gold/custom_sample.jsonl`. Models never see `api_name`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .values import norm
from .schema import FIELD_TYPES

STANDARD = {
    "first_name": "first_name", "last_name": "last_name", "email": "email",
    "phone": "phone", "resume": "resume_file", "resume_text": "resume_text",
    "cover_letter": "cover_letter_file", "cover_letter_text": "cover_letter_text",
    "location": "location_current", "preferred_name": "preferred_name",
}


@dataclass(frozen=True)
class Example:
    board: str
    label: str
    description: str
    ftype: str            # form widget type, e.g. input_text
    options: tuple
    required: bool
    gold: str
    source: str           # "standard" or "custom"


def load_gold(path: Path) -> dict:
    gold = {}
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            key = (r["board"], r["form_hash"], r["fi"])
            if r["gold"] not in FIELD_TYPES:
                raise ValueError(f"unknown gold type: {r['gold']}")
            if key in gold:
                raise ValueError(f"duplicate gold identity: {key}")
            gold[key] = r["gold"]
    return gold


def field_identity(record, index):
    return record["board"], record["form_hash"], index


def semantic_key(record, field):
    # Include all visible context and source category; never silently merge
    # a standard field with a superficially identical custom question.
    return (record["board"], norm(field["label"]),
            field.get("description", ""), field["type"], tuple(field["options"]),
            bool(field.get("required")), field["api_name"] in STANDARD)


def build_with_report(records: list[dict], gold_path: Path):
    """Build examples and report missing labels, conflicts, and unused gold.

    Conflicting semantic duplicates are quarantined entirely, not resolved by
    input order. Exact duplicates with consistent labels count once.
    """
    gold = load_gold(gold_path)
    candidates, conflicts, used = {}, set(), set()
    missing, duplicates, total = 0, 0, 0
    for r in records:
        for fi, f in enumerate(r["fields"]):
            total += 1
            api = f["api_name"]
            if api in STANDARD:
                g, src = STANDARD[api], "standard"
            else:
                identity = field_identity(r, fi)
                g, src = gold.get(identity), "custom"
                if g is None:
                    missing += 1
                    continue
                used.add(identity)
            key = semantic_key(r, f)
            ex = Example(r["board"], f["label"], f.get("description", ""),
                         f["type"], tuple(f["options"]), bool(f.get("required")), g, src)
            if key in candidates:
                duplicates += 1
                if candidates[key].gold != g:
                    conflicts.add(key)
            else:
                candidates[key] = ex
    out = [candidates[k] for k in sorted(candidates) if k not in conflicts]
    report = dict(raw_fields=total, missing_custom_labels=missing,
                  duplicate_labeled_fields=duplicates, conflicting_groups=len(conflicts),
                  unused_gold_labels=len(set(gold)-used), examples=len(out),
                  custom_examples=sum(e.source == "custom" for e in out),
                  boards=len({e.board for e in out}))
    return out, report


def build(records: list[dict], gold_path: Path) -> list[Example]:
    return build_with_report(records, gold_path)[0]
