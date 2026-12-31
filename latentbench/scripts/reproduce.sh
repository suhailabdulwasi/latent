#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=reproduction
mkdir -p "$out"
snapshot=data/snapshots/2026-12-08.jsonl.gz
gold=data/gold/custom_sample.jsonl
test -f "$snapshot"
test -f "$gold"
git rev-parse HEAD > "$out/git-head.txt"
python --version > "$out/python-version.txt"
python -m pip freeze > "$out/dependencies.txt"
sha256sum "$snapshot" "$gold" > "$out/input-sha256.txt"
python -m latentbench dataset-report --snapshot "$snapshot" > "$out/dataset-report.json"
python -m latentbench.cluster_stress > "$out/cluster-stress.json"
# The historical data was previously exposed; this is exploratory.
# Each execution writes a new manifest, never reuses another dataset's split.
test ! -e "$out/manifest.json"
python -m latentbench freeze --snapshot "$snapshot" --out "$out/manifest.json"
python -m latentbench evaluate --snapshot "$snapshot" --manifest "$out/manifest.json" --scope custom --alpha .10 --delta .10 --out "$out/custom.json" | tee "$out/custom.log"
python -m latentbench evaluate --snapshot "$snapshot" --manifest "$out/manifest.json" --scope all --alpha .05 --delta .10 --out "$out/all.json" | tee "$out/all.log"
python -m latentbench audit-sheet --snapshot "$snapshot" --n 200 --out "$out/audit-sheet.csv"
python -m pytest -q | tee "$out/pytest.log"
