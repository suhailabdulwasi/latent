"""Label-free template drift between two snapshots: which forms changed, and
how many fields were added, removed or altered."""
from __future__ import annotations

from .values import norm


def _key(f):
    return (norm(f["label"]), f["type"], tuple(f["options"]))


def diff(old: list[dict], new: list[dict]) -> dict:
    # compare per board the set of distinct fields across all its forms
    def by_board(recs):
        d = {}
        for r in recs:
            d.setdefault(r["board"], set()).update(_key(f) for f in r["fields"])
        return d
    o, n = by_board(old), by_board(new)
    both = sorted(set(o) & set(n))
    changed = [b for b in both if o[b] != n[b]]
    added = sum(len(n[b] - o[b]) for b in both)
    removed = sum(len(o[b] - n[b]) for b in both)
    return {"boards_compared": len(both), "boards_with_changed_fields": len(changed),
            "fields_added": added, "fields_removed": removed,
            "changed_boards": changed[:50]}
