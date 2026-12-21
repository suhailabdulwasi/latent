import itertools
import math
import numpy as np
import pytest
from latentbench.cluster_risk import (
    log_boundary_evidence, select_cluster_planned, select_cluster_threshold,
)

def test_boundary_exact_null_expectation():
    alpha = .1
    expectation = 0.
    for pattern in itertools.product([0, 1], repeat=5):
        k = sum(pattern)
        expectation += alpha**k * (1-alpha)**(5-k) * math.exp(
            log_boundary_evidence(np.ones(5), pattern, alpha))
    assert expectation == pytest.approx(1.)

def test_boundary_handles_zero_wealth():
    assert log_boundary_evidence([1], [1], .1) == -math.inf

def test_planned_search_recovers_from_empty_strict_threshold():
    n = 100
    args = (np.full(n, .8), np.zeros(n), np.ones(n), np.arange(n))
    assert not select_cluster_threshold(*args, grid=[.95, .8]).certified
    selected = select_cluster_planned(*args, grid=[.95, .8])
    assert selected.certified and selected.threshold == .8

def test_planned_search_pays_multiplicity_cost():
    n = 30
    args = (np.ones(n), np.zeros(n), np.ones(n), np.arange(n))
    assert select_cluster_threshold(*args, grid=[.9], evidence_fn=log_boundary_evidence).certified
    assert not select_cluster_planned(*args, grid=[.9,.8,.7], evidence_fn=log_boundary_evidence).certified

def test_planned_search_abstains_when_all_harmful():
    n = 100
    selected = select_cluster_planned(np.ones(n), np.ones(n), np.ones(n), np.arange(n), grid=[.9,.8])
    assert not selected.certified
