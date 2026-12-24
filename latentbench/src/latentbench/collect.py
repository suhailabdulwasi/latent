"""Collect application-form definitions from public Greenhouse job boards.

Only the documented job-board API is used (boards-api.greenhouse.io). Nothing
is submitted and no application page is rendered. For each job we keep the form
definition (labels, field types, options) and drop the job description text.

A snapshot is one JSONL file per day: one record per distinct form per board.
Identical forms posted under many jobs are merged and counted.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import time
import re
import urllib.error
import urllib.request
from pathlib import Path

API = "https://boards-api.greenhouse.io/v1/boards"
USER_AGENT = "latentbench/0.1 (research; github.com/suhailabdulwasi/latent)"


def _get(url: str, retries: int = 3, timeout: float = 20.0):
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            if e.code in (401, 403, 429):
                raise PermissionError(f"collection halted on HTTP {e.code}; review access/rate limits") from e
            last = e
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = e
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"failed after {retries} tries: {url}: {last}")


def _field(q: dict, f: dict) -> dict:
    return {
        "label": (q.get("label") or "").strip(),
        "description": (q.get("description") or "").strip(),
        "required": bool(q.get("required")),
        "api_name": f.get("name", ""),
        "type": f.get("type", ""),
        "options": [v.get("label", "") for v in (f.get("values") or [])],
    }


def extract_form(job: dict) -> list[dict]:
    """Flatten a job's question groups into one field list."""
    fields: list[dict] = []
    groups = []
    groups += job.get("questions") or []
    groups += job.get("location_questions") or []
    demo = job.get("demographic_questions") or {}
    for q in demo.get("questions") or []:
        groups.append(q)
    for q in groups:
        subs = q.get("fields")
        if subs is None:
            # demographic questions carry their answer options at the top level
            subs = [{"name": str(q.get("id", "")), "type": q.get("type", ""),
                     "values": [{"label": a.get("label", "")} for a in q.get("answer_options") or []]}]
        for f in subs:
            if f.get("type") == "input_hidden":
                continue
            fields.append(_field(q, f))
    return fields


def form_hash(fields: list[dict]) -> str:
    """Hash of everything a user-facing template change would alter."""
    core = [(f["label"], f["type"], f["required"], tuple(f["options"])) for f in fields]
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]


def form_hash_v2(fields: list[dict]) -> str:
    """Versioned full-context identity. Historical v1 snapshots are unchanged."""
    payload = {"version": 2, "fields": fields}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def snapshot_board(slug: str, max_jobs: int, delay: float = 1.0) -> list[dict]:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", slug) or max_jobs < 1 or delay < 1:
        raise ValueError("invalid board, job limit or delay below one second")
    time.sleep(delay)
    listing = _get(f"{API}/{slug}/jobs")
    if not listing or not listing.get("jobs"):
        return []
    jobs = listing["jobs"][:max_jobs]
    forms: dict[str, dict] = {}
    for j in jobs:
        time.sleep(delay)
        detail = _get(f"{API}/{slug}/jobs/{j['id']}?questions=true")
        if not detail:
            continue
        fields = extract_form(detail)
        if not fields:
            continue
        h = form_hash_v2(fields)
        rec = forms.setdefault(h, {
            "board": slug, "vendor": "greenhouse", "form_hash": h,
            "hash_version": 2, "source_api": API,
            "company": detail.get("company_name") or slug,
            "fields": fields, "job_ids": [], "sample_url": detail.get("absolute_url"),
        })
        rec["job_ids"].append(j["id"])
    return list(forms.values())


def run(boards: list[str], out_dir: Path, max_jobs: int = 8,
        date: str | None = None) -> Path:
    day = date or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    out = out_dir / f"{day}.jsonl.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    n_forms = n_boards = 0
    if out.exists():
        raise FileExistsError(f"refusing to overwrite snapshot: {out}")
    temporary = out.with_suffix(".partial")
    with gzip.open(temporary, "xt", encoding="utf-8") as fh:
        for slug in boards:
            try:
                recs = snapshot_board(slug, max_jobs)
            except RuntimeError as e:
                print(f"skip {slug}: {e}")
                continue
            if recs:
                n_boards += 1
            for r in recs:
                r["snapshot_date"] = day
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                n_forms += 1
    temporary.rename(out)
    print(f"{day}: {n_forms} forms from {n_boards} boards -> {out}")
    return out


def load(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]
