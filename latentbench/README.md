# LatentBench

Can an application-filling agent keep a statistical bound on harmful fills
when it meets forms from companies it has never seen, and can it notice when
that bound stops holding?

LatentBench is the evaluation and risk-control layer for form filling. It
collects public form definitions, labels what each field asks, and measures
three things: how often an agent fills a field wrongly, how much it fills
anyway, and whether a stated bound on wrong fills survives on held-out
companies.

## What is here

| Module | Purpose |
|---|---|
| `collect.py` | Daily snapshot of public Greenhouse form definitions (public documented job board API, no login, no submission) |
| `schema.py`, `values.py`, `profiles.py` | 47 canonical field types, value derivation, synthetic applicant profiles |
| `data.py` | Joins snapshots with gold types |
| `rules.py`, `models.py` | Tier 0 regex rules, tier 1 logistic regression, temperature scaling |
| `risk.py` | Learn-then-Test threshold with Clopper-Pearson bound, per-class thresholds |
| `cluster_risk.py` | All-field company-cluster betting certificate under independent-company sampling |
| `drift.py` | Anytime-valid betting martingale for the harmful-fill rate |
| `evaluate.py` | Company-grouped splits, naive vs certified comparison, risk-coverage curve |
| `annotate.py` | Audit sheet and Cohen's kappa for a second annotator |

## Run

```
pip install -e ".[dev]"
python -m latentbench evaluate --scope custom --alpha 0.10 --delta 0.10 --jobs 2
python -m latentbench collect          # new snapshot
python -m latentbench drift OLD NEW    # label-free template diff
python -m latentbench audit-sheet      # sample for a second annotator
pytest
```

## Research-rigor revision

The company-balanced certificate is a conservative alternative to exploratory
field-level bounds. It samples one field per company and requires independent,
representative companies. The existing board list is a convenience sample.
Repeated split summaries are descriptive, not confidence intervals. A zero-fill
policy has undefined selective risk. The class-wise variant uses a family-wise
error budget; regenerate old audit sheets to include stable field identities.
The cluster variant uses all in-scope labeled fields per company without assuming within-company independence. See the mathematical derivation in [docs/METHOD.md](docs/METHOD.md).
Historical results below predate these changes; no revised empirical results
are claimed until the experiments are rerun.

## Results

See [results/RESULTS.md](results/RESULTS.md). Only measured numbers are reported there.

## Verified and not verified

Verified: Greenhouse's public board API returns structured form definitions;
the code paths run and the tests pass.

Not verified: label quality. Labels were drafted by one annotator and have not
been audited. Second-annotator agreement is pending. Gold coverage is a uniform
random sample of custom fields, not every field.

Not established: behavior under change over time. There is one snapshot day.
The company-grouped split tests cross-company shift only.

## Ethics and terms

The collector reads the public Greenhouse job board API that is documented for
this purpose, with a descriptive User-Agent and delays between requests. It
never submits an application and never logs in. All applicant data is
synthetic. Hidden fields are dropped.

## Further reading

[docs/METHOD.md](docs/METHOD.md), [docs/ROADMAP.md](docs/ROADMAP.md)
