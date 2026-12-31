"""Post-deployment monitoring of the harmful-fill rate.

A certificate from calibration data assumes exchangeability. When a vendor
changes a form template that assumption can fail silently. HarmMonitor is an
anytime-valid sequential test of H0: harm probability <= alpha, using
testing by betting (Shafer and Vovk; Waudby-Smith and Ramdas). For each bet
size b in a grid, wealth_t(b) = prod (1 + b (x_i - alpha)), x_i in {0,1} the
observed harm. Under the conditional null E[x_i | past] <= alpha (not merely a marginal
mean bound), each wealth process is a nonnegative supermartingale,
so is their average. By Ville's inequality P(sup_t wealth_t >= 1/delta) <= delta
for the whole infinite stream, so peeking at every step is allowed.

Harm labels need feedback (for example a user correcting an autofilled field);
this class does not obtain them.
"""
from __future__ import annotations

import math
from collections import deque

import numpy as np


class HarmMonitor:
    def __init__(self, alpha: float, delta: float = 0.01, n_bets: int = 64):
        if not (0 < alpha < 1 and 0 < delta < 1) or not isinstance(n_bets, int) or n_bets < 2:
            raise ValueError('alpha and delta must be in (0,1); n_bets >= 2')
        self.alpha, self.delta = alpha, delta
        # bets in [0, 1/alpha): keeps 1 + b (x - alpha) > 0 for x in {0, 1}
        self.bets = np.linspace(0.0, 1.0 / alpha, n_bets, endpoint=False)[1:]
        self.logw = np.zeros(len(self.bets))
        self.t = 0
        self.alarm_at: int | None = None

    def update(self, harm: int) -> bool:
        if harm not in (0, 1):
            raise ValueError('harm must be binary')
        self.t += 1
        self.logw += np.log1p(self.bets * (harm - self.alpha))
        if self.alarm_at is None and self.log_wealth >= math.log(1 / self.delta):
            self.alarm_at = self.t
        return self.alarm_at is not None

    @property
    def log_wealth(self) -> float:
        m = self.logw.max()
        return float(m + np.log(np.mean(np.exp(self.logw - m))))

    @property
    def alarmed(self) -> bool:
        return self.alarm_at is not None


class RollingRate:
    """Plain rolling harmful-fill rate. Not a valid test, kept as a baseline."""

    def __init__(self, window: int = 100):
        self.buf = deque(maxlen=window)

    def update(self, harm: int) -> float:
        self.buf.append(harm)
        return sum(self.buf) / len(self.buf)
