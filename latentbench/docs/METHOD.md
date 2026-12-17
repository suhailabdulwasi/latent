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
most alpha among filled fields, if calibration and deployment fields are
exchangeable. A Mondrian variant gives one threshold per sensitivity class.

Minimum evidence: with zero observed harms, certification needs
n >= ln(delta) / ln(1 - alpha) filled calibration fields (22 at alpha 0.10,
delta 0.10; 45 at alpha 0.05, delta 0.10).

## Splits

Whole companies go to train (55 percent), calibration (25 percent) or test
(20 percent), re-drawn for each of 30 seeds. Splitting by field would leak
company templates and break exchangeability. Test sets across seeds overlap, so
the pooled intervals understate uncertainty.

## Drift monitor

`drift.HarmMonitor` is a testing-by-betting martingale on the stream of
observed harms, averaged over 63 bet sizes. Under H0 (harm rate <= alpha) it is
a nonnegative supermartingale, so by Ville's inequality the probability that it
ever reaches 1/delta is at most delta, however often it is checked. It needs
harm feedback, for example a user correcting a filled field. Tests use
simulated streams and are labelled as simulation.

## What this does not establish

- Gold labels are single-annotator and unaudited.
- One snapshot day, Greenhouse only. Cross-company shift is tested; shift over time is not.
- Synthetic profiles. No real applications were submitted.
- The rules were written while looking at this snapshot, so tier 0 numbers are optimistic.
