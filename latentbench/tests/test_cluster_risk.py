import itertools
import math

import numpy as np
import pytest

from latentbench.cluster_risk import (
    company_fractions, log_evidence, select_cluster_threshold,
)


def test_company_fractions_equal_weight_and_ignore_unfilled_harm():
    a, h = company_fractions([1, 1, 0, 1], [1, 0, 1, 0], ["a", "a", "a", "b"])
    np.testing.assert_allclose(a, [2 / 3, 1])
    np.testing.assert_allclose(h, [1 / 3, 0])


def test_replication_within_company_cannot_inflate_evidence():
    base = select_cluster_threshold([1, 1], [0, 0], [1, 1], ["a", "b"])
    rep = select_cluster_threshold([1] * 2000, [0] * 2000, [1] * 2000,
                                   ["a"] * 1000 + ["b"] * 1000)
    assert base == rep
    assert not rep.certified


def test_sufficient_clean_companies_can_certify():
    n = 40
    s = select_cluster_threshold(np.ones(n), np.zeros(n), np.ones(n), np.arange(n))
    assert s.certified
    assert s.threshold == .3
    assert s.log_evidence >= math.log(10)


def test_abstaining_everywhere_cannot_certify():
    s = select_cluster_threshold(np.ones(100), np.zeros(100), np.zeros(100), np.arange(100))
    assert not s.certified
    assert np.isinf(s.threshold)


def test_fixed_sequence_stops_at_first_failure():
    # The looser threshold would have enough accepted clean companies,
    # but the first threshold does not; skipping it is not allowed.
    n = 50
    s = select_cluster_threshold(np.full(n, .8), np.zeros(n), np.ones(n),
                                 np.arange(n), grid=[.9, .8])
    assert not s.certified


def test_exact_null_expectation_with_dependent_fields():
    # Independent companies, but arbitrary dependence within each company.
    # Each company is either entirely correct or entirely harmful. At the
    # boundary null, exact expectation over all binary configurations is 1.
    alpha = .2
    n = 5
    expectation = 0.
    for pattern in itertools.product([0, 1], repeat=n):
        k = sum(pattern)
        probability = alpha**k * (1-alpha)**(n-k)
        expectation += probability * math.exp(log_evidence(np.ones(n), pattern, alpha))
    assert expectation == pytest.approx(1.)


def test_exact_fractional_null_expectation():
    # More than one field per company; expected harm / coverage = .1.
    # Two equally probable outcomes: (A,H)=(.5,0), (1,.15).
    expectation = 0.
    for pattern in itertools.product([0, 1], repeat=4):
        a = [.5 if v == 0 else 1. for v in pattern]
        h = [0. if v == 0 else .15 for v in pattern]
        expectation += math.exp(log_evidence(a, h, .1)) / 16
    assert expectation == pytest.approx(1.)


@pytest.mark.parametrize("a,h", [([.2],[.3]), ([1.1],[0]), ([float("nan")],[0])])
def test_invalid_fractions_rejected(a, h):
    with pytest.raises(ValueError):
        log_evidence(a, h, .1)


def test_exact_stress_demonstrates_pseudoreplication():
    from latentbench.cluster_stress import stress
    row = stress(50, 20, .15)
    assert row["field_iid_certificate_probability"] > .1
    assert row["company_cp_certificate_probability"] <= .1
    assert row["cluster_e_certificate_probability"] <= .1
    assert stress(50, 1, .15)["cluster_e_certificate_probability"] == row["cluster_e_certificate_probability"]
