import math
import numpy as np
from latentbench.risk import (clopper_pearson_upper, clopper_pearson_interval,
                              min_n_to_certify, select_threshold, select_mondrian)


def test_cp_zero_harms_matches_closed_form():
    # k=0: upper = 1 - delta^(1/n)
    assert abs(clopper_pearson_upper(0, 30, 0.1) - (1 - 0.1 ** (1 / 30))) < 1e-9


def test_min_n():
    n = min_n_to_certify(0.1, 0.1)
    assert clopper_pearson_upper(0, n, 0.1) <= 0.1 < clopper_pearson_upper(0, n - 1, 0.1)


def test_interval_contains_point():
    lo, hi = clopper_pearson_interval(3, 50)
    assert lo < 3 / 50 < hi


def test_select_abstains_when_too_few_points():
    s = select_threshold([0.99] * 5, [0] * 5, alpha=0.1, delta=0.1)
    assert not s.certified and math.isinf(s.threshold)


def test_select_certifies_clean_scores():
    rng = np.random.default_rng(0)
    sc = rng.uniform(0.5, 1, 2000)
    harm = (rng.uniform(size=2000) > sc).astype(int)   # harm prob = 1 - score
    s = select_threshold(sc, harm, alpha=0.1, delta=0.1)
    assert s.certified and s.upper_bound <= 0.1


def test_validity_in_simulation():
    """Simulation, not real data: fraction of calibration draws where the chosen
    threshold has true risk > alpha should be at most delta (plus slack)."""
    rng = np.random.default_rng(1)
    alpha, delta, bad, trials = 0.1, 0.1, 0, 300
    for _ in range(trials):
        sc = rng.uniform(0.3, 1, 400)
        harm = (rng.uniform(size=400) > np.minimum(1, sc + 0.02)).astype(int)
        s = select_threshold(sc, harm, alpha, delta)
        if s.certified:
            # true risk of accepting score >= t when harm prob = 1 - (score+.02)
            t = max(s.threshold, 0.3)
            xs = np.linspace(t, 1, 2001)
            true = np.mean(np.maximum(0, 1 - (xs + 0.02)))
            bad += true > alpha
    assert bad / trials <= delta + 0.05


def test_mondrian_returns_per_group():
    sc = np.array([0.99] * 100 + [0.99] * 100)
    harm = np.array([0] * 100 + [1] * 100)
    g = np.array(["a"] * 100 + ["b"] * 100)
    out = select_mondrian(sc, harm, g, 0.1, 0.1)
    assert out["a"].certified and not out["b"].certified
