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
            gold[(r["board"], r["form_hash"], r["fi"])] = r["gold"]
    return gold


def build(records: list[dict], gold_path: Path) -> list[Example]:
    """One example per distinct (board, label, widget, options). Custom fields
    without a gold annotation are excluded."""
    gold = load_gold(gold_path)
    seen, out = set(), []
    for r in records:
        for fi, f in enumerate(r["fields"]):
            api = f["api_name"]
            if api in STANDARD:
                g, src = STANDARD[api], "standard"
            else:
                g, src = gold.get((r["board"], r["form_hash"], fi)), "custom"
                if g is None:
                    continue
            key = (r["board"], norm(f["label"]), f["type"], tuple(f["options"]))
            if key in seen:
                continue
            seen.add(key)
            out.append(Example(r["board"], f["label"], f.get("description", ""),
                               f["type"], tuple(f["options"]), bool(f.get("required")), g, src))
    return out
