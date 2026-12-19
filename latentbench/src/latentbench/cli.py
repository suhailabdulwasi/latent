"""python -m latentbench <command>"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def latest_snapshot() -> Path:
    snaps = sorted((ROOT / "data" / "snapshots").glob("*.jsonl.gz"))
    if not snaps:
        raise SystemExit("no snapshots; run: python -m latentbench collect")
    return snaps[-1]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="latentbench")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("collect", help="take today's snapshot of public Greenhouse forms")
    c.add_argument("--max-jobs", type=int, default=8)

    e = sub.add_parser("evaluate", help="company-grouped evaluation with certified abstention")
    e.add_argument("--scope", choices=["custom", "all"], default="custom")
    e.add_argument("--alpha", type=float, default=0.10)
    e.add_argument("--delta", type=float, default=0.10)
    e.add_argument("--splits", type=int, default=30)
    e.add_argument("--jobs", type=int, default=1)
    e.add_argument("--snapshot", type=Path)
    e.add_argument("--out", type=Path)
    e.add_argument("--manifest", type=Path)
    f = sub.add_parser("freeze", help="freeze a reproducible exploratory split")
    f.add_argument("--snapshot", type=Path)
    f.add_argument("--out", type=Path, required=True)
    f.add_argument("--seed", type=int, default=20261219)

    a = sub.add_parser("audit-sheet", help="draw a sample for a second annotator")
    a.add_argument("--n", type=int, default=150)
    a.add_argument("--snapshot", type=Path)
    a.add_argument("--out", type=Path, default=ROOT / "data" / "gold" / "audit_sheet.csv")
    q = sub.add_parser("dataset-report", help="report missing and conflicting labels")
    q.add_argument("--snapshot", type=Path)
    g = sub.add_parser("agreement", help="agreement between primary labels and a filled audit sheet")
    g.add_argument("sheet", type=Path)

    d = sub.add_parser("drift", help="diff two snapshots (form template changes)")
    d.add_argument("old", type=Path)
    d.add_argument("new", type=Path)

    ar = ap.parse_args(argv)
    gold = ROOT / "data" / "gold" / "custom_sample.jsonl"
    if ar.cmd == "collect":
        from . import collect
        boards = [b.strip() for b in (ROOT / "data" / "boards.txt").read_text().split() if b.strip()]
        print(collect.run(boards, ROOT / "data" / "snapshots", max_jobs=ar.max_jobs))
    elif ar.cmd == "freeze":
        from . import collect, data, protocol
        ex = data.build(collect.load(ar.snapshot or latest_snapshot()), gold)
        protocol.write_manifest(ar.out, protocol.make_manifest(ex, ar.seed))
        print(ar.out)
    elif ar.cmd == "evaluate":
        from . import collect, data, evaluate
        ex = data.build(collect.load(ar.snapshot or latest_snapshot()), gold)
        if ar.manifest:
            from . import protocol
            manifest = json.loads(ar.manifest.read_text())
            partitions = protocol.validate_manifest(ex, manifest)
            res = evaluate.run(ex, ar.scope, ar.alpha, ar.delta, 1, seed=manifest["seed"], jobs=ar.jobs, partitions=partitions)
            res["config"]["manifest"] = manifest
        else:
            res = evaluate.run(ex, ar.scope, ar.alpha, ar.delta, ar.splits, jobs=ar.jobs)
        txt = json.dumps(res, indent=1)
        if ar.out:
            ar.out.write_text(txt)
        for k, v in res.items():
            if k not in ("risk_coverage", "config"):
                print(k, {x: (round(y, 4) if isinstance(y, float) else y) for x, y in v.items()})
    elif ar.cmd == "dataset-report":
        from . import collect, data
        _, report = data.build_with_report(collect.load(ar.snapshot or latest_snapshot()), gold)
        print(json.dumps(report, indent=2))
    elif ar.cmd == "audit-sheet":
        from . import collect
        from .annotate import draw_audit_sheet
        print(draw_audit_sheet(gold, ar.out, ar.n, records=collect.load(ar.snapshot or latest_snapshot())))
    elif ar.cmd == "agreement":
        from .annotate import agreement
        print(json.dumps(agreement(gold, ar.sheet), indent=1))
    elif ar.cmd == "drift":
        from . import collect
        from .drift_report import diff
        print(json.dumps(diff(collect.load(ar.old), collect.load(ar.new)), indent=1))


if __name__ == "__main__":
    main()
