"""Company-level betting tests for selective risk.

Within a company, field outcomes may be arbitrarily dependent. Across
companies, assume independent draws from the same population, conditional
on the trained policy. The target is the ratio of mean company-level harm
and acceptance fractions, not mean per-company conditional risk.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.special import logsumexp

from .risk import default_grid


@dataclass(frozen=True)
class ClusterSelection:
    threshold: float
    n_companies: int
    mean_coverage: float
    mean_harm: float
    log_evidence: float
    certified: bool


def company_fractions(accepted, harm, boards):
    """Return (acceptance, harmful acceptance) fractions per company."""
    accepted, harm, boards = map(np.asarray, (accepted, harm, boards))
    if accepted.ndim != 1 or harm.shape != accepted.shape or boards.shape != accepted.shape:
        raise ValueError("aligned one-dimensional inputs required")
    if not np.isin(accepted, [0, 1]).all() or not np.isin(harm, [0, 1]).all():
        raise ValueError("acceptance and harm must be binary")
    if not len(boards):
        return np.array([], float), np.array([], float)
    _, index = np.unique(boards, return_inverse=True)
    size = np.bincount(index)
    a = np.bincount(index, weights=accepted.astype(float)) / size
    h = np.bincount(index, weights=(accepted.astype(bool) & harm.astype(bool)).astype(float)) / size
    return a, h


def log_evidence(acceptance, harmful, alpha):
    """Log of a fixed mixture of e-values for H0: E[H] >= alpha E[A].

    For D=alpha*A-H, D lies in [-(1-alpha), alpha]. Under H0 its mean
    is nonpositive. Each product of (1+lambda*D) has expectation <=1
    under independent companies, for a fixed lambda in [0,1/(1-alpha)].
    The equally weighted mixture is also an e-value. No within-company
    independence is required. The mixture grid must not be tuned on
    these calibration outcomes.
    """
    a, h = np.asarray(acceptance, float), np.asarray(harmful, float)
    if not 0 < alpha < 1:
        raise ValueError("alpha must be in (0,1)")
    if a.ndim != 1 or h.shape != a.shape or not np.isfinite(a).all() or not np.isfinite(h).all():
        raise ValueError("finite aligned fractions required")
    if np.any((a < 0) | (a > 1) | (h < 0) | (h > a)):
        raise ValueError("require 0 <= harmful <= acceptance <= 1")
    # Normalized bets are fixed in advance; use a stable equivalent factor
    # to avoid negative roundoff at the largest bet.
    bets = np.array([.5, .8, .95, 1.0])
    x = (1 - a) + (a - h) / (1 - alpha)
    factors = (1 - bets[:, None]) + bets[:, None] * x[None, :]
    with np.errstate(divide="ignore"):
        logs = np.log(factors).sum(axis=1)
    return float(logsumexp(logs) - math.log(len(bets)))


def select_cluster_threshold(scores, harm, eligible, boards, alpha=.1, delta=.1, grid=None, evidence_fn=log_evidence):
    """Fixed-sequence risk control at company level, using all labeled fields.

    At each prespecified threshold reject the null when e >= 1/delta.
    Stop at the first nonrejection; return abstention if none pass.
    The probability of certifying any false null is controlled by testing
    the first true null in the fixed sequence (no monotonicity required).
    This is conditional on independent, representative companies and a
    frozen policy; an exploratory convenience sample is not proof of either.
    """
    if not (0 < alpha < 1 and 0 < delta < 1):
        raise ValueError("alpha and delta must be in (0,1)")
    s, h, eligible, boards = map(np.asarray, (scores, harm, eligible, boards))
    if s.ndim != 1 or any(v.shape != s.shape for v in (h, eligible, boards)):
        raise ValueError("aligned one-dimensional inputs required")
    if not np.isfinite(s).all() or np.any((s < 0) | (s > 1)):
        raise ValueError("scores must be finite probabilities")
    if not np.isin(h, [0, 1]).all() or not np.isin(eligible, [0, 1]).all():
        raise ValueError("harm and eligibility must be binary")
    grid = default_grid() if grid is None else np.asarray(grid, float)
    if grid.ndim != 1 or not len(grid) or not np.isfinite(grid).all() or np.any((grid < 0) | (grid > 1)) or np.any(np.diff(grid) >= 0):
        raise ValueError("grid must be fixed and strictly decreasing")
    best = ClusterSelection(math.inf, len(np.unique(boards)), 0., 0., 0., False)
    for t in grid:
        a, z = company_fractions(eligible.astype(bool) & (s >= t), h, boards)
        e = evidence_fn(a, z, alpha)
        if not len(a) or not a.mean() or e < math.log(1 / delta):
            break
        best = ClusterSelection(float(t), len(a), float(a.mean()), float(z.mean()), e, True)
    return best


def log_boundary_evidence(acceptance, harmful, alpha):
    """Single maximal valid bet, chosen in advance, not from calibration.

    This is a high-power reference when harm is rare and spread across
    companies. One completely harmful accepted company can reduce wealth
    to zero; the mixture remains a robustness baseline.
    """
    a, h = np.asarray(acceptance, float), np.asarray(harmful, float)
    # Reuse validation; no selection between the mixture and boundary bets.
    log_evidence(a, h, alpha)
    factors = (1 - a) + (a - h) / (1 - alpha)
    with np.errstate(divide="ignore"):
        return float(np.log(factors).sum())


def select_cluster_planned(scores, harm, eligible, boards, alpha=.1, delta=.1,
                           grid=None, evidence_fn=log_evidence):
    """Weighted Bonferroni search: skip uninformative strict thresholds.

    Grid and weights must be fixed independently of calibration outcomes.
    All rejections simultaneously control FWER at delta. Unlike fixed
    sequence, an early failure does not prevent testing later thresholds.
    The budget is spread uniformly; select the lowest passing threshold.
    """
    grid = default_grid() if grid is None else np.asarray(grid, float)
    if grid.ndim != 1 or not len(grid) or not np.isfinite(grid).all() or np.any((grid < 0) | (grid > 1)) or np.any(np.diff(grid) >= 0):
        raise ValueError("grid must be fixed and strictly decreasing")
    best = ClusterSelection(math.inf, len(np.unique(boards)), 0., 0., 0., False)
    for t in grid:
        sel = select_cluster_threshold(scores, harm, eligible, boards, alpha,
                                       delta / len(grid), [t], evidence_fn)
        if sel.certified:
            best = sel
    return best
