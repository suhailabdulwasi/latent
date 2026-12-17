"""Risk control for abstention: certify a bound on harmful autofills.

Setting: each field gets a confidence score. The agent autofills when the score
is at least a threshold t. Harm is a 0/1 loss. We want the harmful-fill rate
among autofilled fields (selective risk) to be at most alpha.

Method: Learn-then-Test (Angelopoulos et al.) with fixed-sequence testing. For
a fixed, data-independent grid of thresholds ordered from strictest to loosest,
test H_t: risk(t) > alpha using an exact binomial (Clopper-Pearson) upper bound
at level delta on the accepted calibration points. Stop at the first threshold
that fails; return the last passing one. With probability >= 1 - delta over the
calibration sample, the selected threshold has true selective risk <= alpha,
provided calibration and deployment fields are exchangeable. We split by company,
so this holds across new companies drawn like the calibration companies. It
does not hold under real template drift, which the drift monitor watches for.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import beta


def clopper_pearson_upper(k: int, n: int, delta: float) -> float:
    """One-sided (1 - delta) upper confidence bound on a binomial proportion."""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta.ppf(1 - delta, k + 1, n - k))


def clopper_pearson_interval(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return lo, hi


def min_n_to_certify(alpha: float, delta: float) -> int:
    """Smallest n accepted points that can certify risk <= alpha with zero
    observed harms: (1 - alpha)^n <= delta."""
    return math.ceil(math.log(delta) / math.log(1 - alpha))


def default_grid(start: float = 0.90, stop: float = 0.30, step: float = 0.01) -> np.ndarray:
    """Fixed thresholds, strictest first. The start is fixed in advance, not
    chosen from data, which keeps fixed-sequence testing valid."""
    return np.round(np.arange(start, stop - 1e-9, -step), 4)


@dataclass
class Selection:
    threshold: float          # inf means abstain on everything
    n_accepted: int
    n_harm: int
    upper_bound: float
    certified: bool


def select_threshold(scores, harm, alpha: float, delta: float, grid=None) -> Selection:
    """Fixed-sequence LTT over a threshold grid. scores/harm are calibration
    arrays for fields that the agent could fill (non human-only, value derivable)."""
    scores = np.asarray(scores, float)
    harm = np.asarray(harm, int)
    grid = default_grid() if grid is None else np.asarray(grid)
    best = Selection(math.inf, 0, 0, 1.0, False)
    for t in grid:
        m = scores >= t
        n = int(m.sum())
        k = int(harm[m].sum())
        ub = clopper_pearson_upper(k, n, delta)
        if ub > alpha:
            break                 # first failure ends the sequence (also if n is too small)
        best = Selection(float(t), n, k, ub, True)
    return best


def select_mondrian(scores, harm, groups, alpha: float, delta: float, grid=None) -> dict:
    """One threshold per group (for example sensitivity class). Each group is
    certified separately at (alpha, delta); a union bound over g groups gives
    simultaneous coverage at level g * delta."""
    scores, harm, groups = np.asarray(scores, float), np.asarray(harm, int), np.asarray(groups)
    return {g: select_threshold(scores[groups == g], harm[groups == g], alpha, delta, grid)
            for g in sorted(set(groups.tolist()))}
