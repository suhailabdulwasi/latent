# Roadmap

Nothing below is built. Each item needs a measurement before it is claimed.

1. Time-ordered evaluation once at least four weeks of daily snapshots exist: train on early weeks, certify, test on later weeks, run the monitor on real template changes.
2. Second annotator on the audit sheet, then report Cohen's kappa and re-score with the audited labels.
3. Tier 2: a language model for the uncertain tail, evaluated on exactly the same loss, with its cost per accepted field. Only added if it improves certified coverage.
4. Online learning from user corrections, with the monitor deciding when to recalibrate.
5. Prompt-injection cases embedded in field descriptions, and repeated-trial reliability (pass^k) for the full agent.
6. Ashby. Its public posting API lists jobs but does not expose application form definitions, so this needs a terms-of-service review before any collection.
