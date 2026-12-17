# Results

Single snapshot (2026-12-08), 84 Greenhouse boards, 1,355 distinct fields
(802 standard, 553 hand-labeled custom). 30 random company-grouped splits
(55 percent train, 25 calibration, 20 test). Synthetic profiles. Labels are
single-annotator and unaudited. Raw output: `custom_a010.json`, `all_a005.json`.
Reproduce with the commands in the README.

Intervals are 95 percent Clopper-Pearson on pooled counts, or bootstrap over
splits for coverage. Test sets overlap across splits, so intervals are too narrow.

## Custom questions only (alpha 0.10, delta 0.10)

| Method | Coverage | Harmful-fill rate | Fills / harms |
|---|---|---|---|
| Rules only | 0.439 | 0.152 [0.134, 0.171] | 1491 / 226 |
| LR, fixed threshold 0.9 | 0.220 | 0.024 [0.014, 0.038] | 748 / 18 |
| LR + rules, fixed threshold 0.9 | 0.259 | 0.028 [0.018, 0.042] | 879 / 25 |
| LR, certified global | 0.158 | 0.062 [0.043, 0.085] | 536 / 33 |
| LR + rules, certified global | 0.173 | 0.080 [0.060, 0.105] | 586 / 47 |
| LR + rules, certified per class | 0.028 | 0.032 [0.007, 0.090] | 94 / 3 |

Calibration: mean test ECE 0.072 raw, 0.077 after temperature scaling (T about 1.10). Type accuracy 0.835.

Readings:
- Rules alone exceed the 10 percent target (15 percent harmful fills).
- The certified threshold kept the pooled harmful-fill rate under 0.10 for every certified variant, but in 14 to 15 of 30 splits the calibration set was too small to certify anything, so the agent abstained entirely. The 0.9 fixed threshold, which carries no guarantee, was safer and covered more fields on this data.
- Adding rule features raised coverage by about one point and did not clearly change harm.
- Temperature scaling did not improve calibration here.

## All fields, standard and custom (alpha 0.05, delta 0.10)

| Method | Coverage | Harmful-fill rate | Fills / harms |
|---|---|---|---|
| Rules only | 0.667 | 0.127 [0.118, 0.136] | 5532 / 702 |
| LR, fixed threshold 0.9 | 0.674 | 0.003 [0.002, 0.005] | 5585 / 18 |
| LR + rules, fixed threshold 0.9 | 0.688 | 0.004 [0.003, 0.006] | 5705 / 25 |
| LR, certified global | 0.724 | 0.022 [0.019, 0.026] | 5999 / 133 |
| LR + rules, certified global | 0.736 | 0.025 [0.022, 0.030] | 6099 / 155 |
| LR + rules, certified per class | 0.680 | 0.020 [0.017, 0.024] | 5636 / 114 |

Standard fields (name, email, phone, resume) are easy and make up most of this
pool, so this table mostly measures them. The custom-only table is the harder
and more informative one.

## Limits

- One snapshot day: no temporal drift has been measured. The drift monitor is tested on simulated streams only.
- Greenhouse only.
- The guarantee needs calibration and deployment fields to be exchangeable; the company split supports that for new companies, not for template changes over time.
- The rules were written while looking at this snapshot.
- Labels are unaudited. Second-annotator agreement has not been computed.
