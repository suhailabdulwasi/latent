# LatentBench release-candidate sprint log

Target: December 29, 2026 (revised). A release candidate is not a claim of publication readiness. Record each milestone, actual verification, artifact links, and blockers here. No production changes or paid services without approval.

## 2026-12-23 — audit and reproducibility kickoff

- Starting branch head: d7cb5085068cfaec895e5aac317cb51f990caf38; 33 commits, 21 changed files in draft PR #1.
- Starting head GitHub Actions push run 50892653226: completed successfully.
- Verified the original snapshot and gold annotation file are present on the branch. These are previously exposed, unaudited exploratory data, not a blind holdout.
- Added fixed-input reproduction script (3c1d95d2ab84ee8ee461f61b59164392e647e4a9) and workflow (bcd63cb2d27d4eba26de9de28d2ba390c1088699). Captures input hashes, commit, environment, dataset report, fixed manifest, custom/all evaluation, synthetic stress test, audit sheet and tests in CI artifacts.
- Recalculated the historical synthetic stress table independently with SciPy binomial probabilities and fixed-mixture e-values; values match the published table to displayed precision. This is synthetic evidence only.
- New workflow execution and its real-data results are not yet verified. Next run must inspect CI, fix failures, and review outputs before reporting revised performance.
- Human annotations, larger representative samples, semantic/transformer models, temporal validation and publication-level evidence remain outstanding.
- Research branch only; no merge, deployment, or application submission.

## 2026-12-23 — early execution of Dec 24 milestone (manual request)

- Verified full historical benchmark run 51381049351 at bcd63cb2d27d4eba26de9de28d2ba390c1088699: both scopes completed, 53 tests passed, 13 artifact files uploaded. Reviewed actual job logs and artifact metadata (ZIP not independently inspected).
- Recorded field-weighted and company-weighted results in results/FROZEN_EXPLORATORY.md (5c78a6d65995a54d0de2bc84c3e7939b3227e8e1).
- Custom split: 118 fields, 16 test boards; fixed LR+rules filled 26, zero observed harms. All-field split: 290 fields, 17 test boards; fixed LR+rules filled 193, zero observed harms. All five company certification variants abstained in both scopes. These are exploratory, unaudited historical data, not a blind holdout.
- Added exact runtime version pins observed in the successful run (5ae2150d9783fed76d43281cc974732077ac04ef) and expanded benchmark triggers to code/test/data changes (1a1a8615c17f2a03fa0099d2e588b0fef2ed0da6). Verification of the pinned rerun remains pending.
- Dec 24 core verification completed early. Next scheduled run should check the pinned rerun, then advance the Dec 25 data/provenance milestone if green; do not repeat completed work. Independent human review and adequate company-level calibration evidence remain necessary.
- No new real data collection, model superiority claim, production changes or paid services.

## 2026-12-25 — collection prerequisite verification

- Starting head 69c33d672295e11500cef00acc3aa0cb7fab384d, draft PR #1 open, 41 commits. Push CI 51609094226 and reproduction 51609094317 succeeded; reproduction logs confirm 53 passed and audit-sheet.csv generated.
- Added six offline regression cases for v2 full-context identity, immediate stop on 401/403/429, snapshot provenance and overwrite refusal, and nonpublication of a rate-limited partial snapshot. Commit 57b3d5e3e73a90791dc70c8e21054dadb8e918a1. New CI status at logging: [{"id":51794220645,"status":"queued","conclusion":null},{"id":51794220717,"status":"queued","conclusion":null}]. Command: python -m pytest -q.
- Rechecked https://docs.greenhouse.io/job-board and https://support.greenhouse.io/hc/en-us/articles/10568627186203-Greenhouse-API-overview on Dec 25: public GET form retrieval documented, rate limiting possible; no blanket research redistribution authorization established. No live expansion or new applicant data. Historical audit sheet generated, independent human labels pending. Existing exploratory sample sizes unchanged.
- Revised target Dec 29. Semantic model remains pending; prioritize verifying new tests then proceed using existing historical data, explicitly exploratory. AI-assisted implementation; no production changes.

## Milestone order (original schedule; superseded by revised target)

1. Dec 24: verify reproducibility workflow, inspect real-data artifacts and report results; expand evaluation only when feasible.
2. Dec 25: provenance, permitted collection expansion, blinded audit sheet and human validation requirements.
3. Dec 26: semantic embedding baseline with fixed train-only tuning.
4. Dec 27: transformer adapter and matched experiments as compute allows.
5. Dec 28: statistical power, paired holdout uncertainty, and ablation protocol.
6. Dec 29: temporal/cross-platform tests where authorized data exists; otherwise synthetic robustness and explicit blockers.
7. Dec 30: evidence review, literature comparison, failure analysis.
8. Dec 31: technical paper draft, reproduction package, isolated integration prototype/design.
9. Jan 1: verification and release candidate audit, remaining limitations and handoff.

If a prerequisite is missing, prioritize resolving it over pretending that a later milestone is complete.


## 2026-12-30 — overdue semantic baseline implementation

- Starting head a61f51d3fafa25468f3c1eb480139a1a535e0887 (43 commits); push CI 51794236180 passed. December 29 deadline missed.
- Implemented local latent semantic analysis (TF-IDF + fixed 64-dimensional capped truncated SVD + logistic regression) in 375dece2c66fee81bc86f4b0bc311b22f870caa2. This is an offline learned embedding baseline, not Sentence-BERT or a pretrained transformer.
- Matched grouped evaluation integration in 2a91e194630d5e416747c9aadf6e214c9d950b17; 18 policy variants, fixed threshold and company-cluster policy, same partitions and synthetic profiles. SVD fitted only within each training fold; dimension and C fixed in advance.
- Regression tests in 7a26bf031e8cbdda45b29784b6c4879576198ec2; command python -m pytest -q; benchmark command bash scripts/reproduce.sh. New CI and real historical results not yet verified at logging.
- No new data or independently audited labels; prior benchmark remains exploratory. Pretrained transformer, independent human review, new authorized samples, temporal validation, paper and production integration still incomplete. No paid services or production changes. AI-assisted implementation.
