# Method

## Task

Given one field of a job application form, decide whether an agent may fill it
without a person, and with what value. The agent sees label, description,
widget type and options. It never sees the API name.

## Types and sensitivity

Each field resolves to one of 47 canonical types (`schema.py`), grouped into
three classes: basic (name, links, education), sensitive (work authorization,
sponsorship, voluntary self-identification) and human (essay, consent, other).
Human-only types are never filled.

## Models

| Tier | What | Notes |
|---|---|---|
| 0 | Regex rules on the label | Deterministic. No confidence, no guarantee. |
| 1 | TF-IDF (word and character n-grams of the label, option text, widget type) plus rule-hit indicators into multinomial logistic regression | Temperature scaling fitted on out-of-fold training logits |

## Harm

For an autofilled field, harm is 1 if the value the agent would write differs
from the value implied by the gold type under the same synthetic profile. That
includes filling a field whose gold type is human-only. Abstaining is 0. If the
predicted type is human-only, or no value can be derived from the options, the
agent abstains.

## Certified threshold

Learn-then-Test with fixed-sequence testing (`risk.py`). Thresholds from 0.90
down to 0.30 in steps of 0.01, fixed in advance. At each threshold take the
calibration fields the agent would fill, compute a Clopper-Pearson upper bound
on the harm rate at level delta, stop at the first threshold whose bound exceeds
alpha, and return the last one that passed. With probability at least 1 - delta
over the calibration sample, the chosen threshold has true harmful-fill rate at
most alpha among filled fields, if accepted calibration outcomes have the required independent binomial
sampling law. Within-company dependence can invalidate this assumption, so
field-level certificates are exploratory. The Mondrian variant allocates
delta / number of observed predicted sensitivity classes to each class;
this controls family-wise failure under the same sampling assumptions. The
classes are predicted classes, not true sensitivity labels.

Minimum evidence: with zero observed harms, certification needs
n >= ln(delta) / ln(1 - alpha) filled calibration fields (22 at alpha 0.10,
delta 0.10; 45 at alpha 0.05, delta 0.10).

## Splits

Whole companies go to train (55 percent), calibration (25 percent) or test
(20 percent), re-drawn for each of 30 seeds. Splitting by field can leak company templates. Company grouping alone does not
prove independent fields or representative company sampling. Test sets across
seeds overlap. New output reports descriptive split quantiles, not confidence
intervals, and undefined selective risk is null when no fields are filled.

## Company-balanced certificate

Sample one field uniformly from each calibration company before inspecting
scores, eligibility, or harms. Then apply fixed-sequence LTT to the eligible
sampled fields. Test using independently seeded one-field-per-company draws.
The target is a uniformly sampled company followed by a uniformly sampled
in-scope field, conditional on filling. This differs from field-weighted risk.
The claim requires independently and identically sampled companies and
independently drawn profiles; the convenience board list does not establish
population representativeness. With 84 boards and about 21 calibration boards,
certification at alpha=.10 and delta=.10 is impossible even with zero harms
if fewer than 22 sampled fields are eligible and accepted. Report abstention,
not zero risk. This is a deliberately conservative reference method.

## Drift monitor

`drift.HarmMonitor` is a testing-by-betting martingale on the stream of
observed harms, averaged over 63 bet sizes. Under H0 (conditional expected harm given the past <= alpha) it is
a nonnegative supermartingale, so by Ville's inequality the probability that it
ever reaches 1/delta is at most delta, however often it is checked. It needs
harm feedback, for example a user correcting a filled field. Tests use
simulated streams and are labelled as simulation.

## What this does not establish

- Gold labels are single-annotator and unaudited.
- One snapshot day, Greenhouse only. Cross-company shift is tested; shift over time is not.
- Synthetic profiles. No real applications were submitted.
- The rules were written while looking at this snapshot, so tier 0 numbers are optimistic.


## Frozen exploratory protocol

From latentbench/:

```sh
python -m latentbench freeze --out manifest.json
python -m latentbench evaluate --manifest manifest.json --scope custom --out evaluation.json
```

The manifest stores disjoint company partitions, a fixed seed and a SHA-256
fingerprint of the complete labeled example multiset. It rejects changed
labels or features, changed membership, and overlapping partitions.
Freeze on newly collected data before accessing test results for a genuinely
confirmatory study; the existing snapshot has already been used during
development and cannot become an untouched holdout by changing its split.

Company-balanced baseline methods share the same sampled test fields:
rules, uncalibrated LR, LR plus rules, temperature-scaled LR plus rules at
a fixed 0.9 threshold, and company-balanced LTT. Compare these methods
with one another, not directly with field-weighted results.
Do not select a winner by inspecting the confirmatory test set.

## Annotation quality gates

Run `python -m latentbench dataset-report` to inspect missing labels, conflicting
semantic duplicates, unused gold identities and usable examples. Conflicting
labels for identical visible field context are quarantined, not silently picked.
Descriptions, required status and source category distinguish otherwise similar
fields. The new dataset definition may change historical counts.

Run `python -m latentbench audit-sheet --n 150 --out audit.csv` for a blinded
second-annotator sheet with full available field context and stable identities.
Use the schema codebook, do not inspect primary labels or predictions, and
record ambiguity in notes. After completing the sheet, run
`python -m latentbench agreement audit.csv`. Report disagreements, raw
agreement and kappa (undefined for degenerate marginals); adjudicate before
changing gold labels. Do not treat an AI-generated second pass as independent
human validation. No human audit has been completed by this revision.


## All-field company-cluster betting certificate

The one-field-per-company certificate is a useful reference, but discards
most labeled observations. The cluster method uses every in-scope field,
allowing arbitrary within-company dependence. For company j and frozen
threshold t, define A_j as the fraction of fields filled, and H_j as the
fraction filled incorrectly. Both are in [0,1] and H_j <= A_j.

The population estimand is R(t) = E[H_j] / E[A_j] when E[A_j] > 0.
This is the risk of a uniformly sampled company and uniformly sampled
in-scope labeled field, conditional on acceptance. It is neither the
field-volume-weighted risk nor E[H_j / A_j].

For H0: E[H_j] >= alpha E[A_j], set D_j = alpha A_j - H_j.
Then E[D_j] <= 0 and D_j >= -(1-alpha). For any fixed
lambda in [0, 1/(1-alpha)], the product of (1 + lambda D_j)
is nonnegative and has expectation at most 1 under independent
companies with a common distribution (conditional on the frozen model).
A fixed mixture of four such products is also an e-value. Normalized
bets are 0.5, 0.8, 0.95 and 1.0, divided by (1-alpha). Reject a threshold's
null only when the mixture e-value >= 1/delta. Markov's inequality
bounds false rejection by delta. Testing thresholds in a fixed sequence
and stopping at the first nonrejection controls the probability of
rejecting any true null by delta: it requires rejection of the first
true null. No monotonic risk assumption is needed.

This is a distribution-free bounded-outcome test under the stated
company sampling assumption. It is not a claim about arbitrary
distribution shift, unlabeled fields, real applicants or every individual
company. The current convenience dataset does not establish the sampling
assumption. The method may be conservative and return no certificate.
Replicating all fields within a company leaves its fractions unchanged.

The evaluation uses identical test companies and sampled test fields for
all company-balanced methods, and additionally reports all-field
company-weighted coverage and risk using exact within-company fractions.
These are descriptive estimates, not independent confidence intervals.
A zero-coverage result has undefined selective risk. The number of
certified splits is reported separately. No result from this method is
claimed until experiments are run and reviewed.


## Certification power ablations

Three prespecified alternatives supplement the original fixed-sequence
mixture. The boundary bet uses lambda=1/(1-alpha) and is a valid e-value
by the same product argument. It can have zero wealth after one fully
harmful accepted company, so it need not outperform the mixture.

The planned search evaluates four fixed candidates (.95,.8,.6,.4)
using a uniform Bonferroni allocation delta/4. It can continue after an
uninformative strict threshold. The train-planned search uses distinct
50th, 80th and 95th percentiles of grouped out-of-fold training
confidence scores (temperature fitted on those training scores), with
delta divided by the number of distinct candidates. Conditional on the
training data, the grid is fixed before calibration. The union bound
controls any false rejection within each search; the lowest passing
threshold is chosen. Each variant has its own error budget; selecting
a winner after seeing calibration or test outcomes would require an
additional independent selection stage or joint error control. The
benchmark compares variants; it does not certify a post-hoc winner.

Report matched company-weighted coverage and risk, certified splits,
and abstention. No empirical power improvement is asserted before
rerunning the benchmark. Binary and singleton classifier folds and
empty option vocabularies are now supported to make grouped evaluation
less brittle on rare labels.
