# Frozen exploratory evaluation — verified 2026-12-23 (Dec 24 milestone)

Source: [GitHub Actions run 51381049351](https://github.com/suhailabdulwasi/latent/actions/runs/51381049351), commit bcd63cb2d27d4eba26de9de28d2ba390c1088699. [Artifact 17683746177](https://github.com/suhailabdulwasi/latent/actions/runs/51381049351/artifacts/17683746177), SHA-256 c9a008544c8edb6032decbd2483841b06938d021d7b6a60e63e8c792be7287cc, 13 files uploaded. Values below transcribed from the actual job log; ZIP contents not independently inspected. Historical December 8 Greenhouse snapshot, synthetic profiles, one frozen exploratory split, previously exposed labels, no independent annotation. Not a confirmatory test.

## Field-weighted metrics

| Method | Custom coverage (118 fields) | Harms / fills | All coverage (290 fields) | Harms / fills |
|---|---:|---:|---:|---:|
| Rules | 39.83% | 6/47 | 64.48% | 23/187 |
| LR fixed .9 | 18.64% | 0/22 | 64.83% | 0/188 |
| LR + rules fixed .9 | 22.03% | 0/26 | 66.55% | 0/193 |
| LR field LTT | 25.42% | 2/30 | 70.69% | 6/205 |
| LR + rules field LTT | 20.34% | 0/24 | 71.03% | 6/206 |
| LR + rules field Mondrian | 0% | 0/0 | 65.86% | 6/191 |

Field-level LTT is exploratory because within-company dependence invalidates the assumed binomial sampling law. Zero observed harms is not proof of zero population risk. Zero fills means undefined selective risk, not zero risk.

## Company-weighted metrics (all labeled test fields within each board)

| Method | Custom coverage | Custom risk | All coverage | All risk |
|---|---:|---:|---:|---:|
| Rules | 40.94% | 9.23% | 65.74% | 11.79% |
| LR fixed .9 | 22.25% | 0% | 67.60% | 0% |
| LR + rules fixed .9 | 24.97% | 0% | 69.05% | 0% |
| LR + rules calibrated fixed .9 | 23.57% | 0% | 68.47% | 0% |
| One-field-per-company LTT | 0% | undefined | 0% | undefined |
| Cluster mixture LTT | 0% | undefined | 0% | undefined |
| Cluster boundary LTT | 0% | undefined | 0% | undefined |
| Cluster planned LTT | 0% | undefined | 0% | undefined |
| Cluster train-planned LTT | 0% | undefined | 0% | undefined |

There were 16 in-scope custom test companies and 17 all-field test companies. All five company certificate variants abstained in both scopes. This is consistent with limited independent calibration evidence, not evidence that the fixed baseline satisfies a population guarantee. At 10% risk and 10% failure probability even an ideal one-field-per-company zero-harm calibration needs 22 accepted companies; at 5% risk it needs 45. With imperfect coverage or nonzero harms, more are required.

Custom type accuracy 79.66%, ECE 12.17% raw / 8.89% calibrated; all-field accuracy 90.69%, ECE 5.25% / 3.76%. One split only; no inference about superiority or temporal robustness.

## Execution

Python 3.12.16; numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, pytest 9.2.0. Full reproduction completed and 53 tests passed, one sklearn deprecation warning. The artifact contains the dataset report, split manifest, input hashes, dependency inventory, evaluation JSONs, synthetic stress output and blinded audit sheet. Next priority is independent company recruitment and human label review; no further tuning on this exposed test split for confirmatory claims.
