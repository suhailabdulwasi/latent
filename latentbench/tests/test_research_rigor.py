import numpy as np
import pytest

from latentbench.risk import (
    company_sample_indices, select_company_threshold, select_mondrian,
    select_threshold,
)
from latentbench.drift import HarmMonitor


def test_company_sampling_independent_of_score_and_one_per_board():
    boards = np.array(["a"] * 100 + ["b"] * 2 + ["c"])
    idx = company_sample_indices(boards, 42)
    assert len(idx) == 3
    assert set(boards[idx]) == {"a", "b", "c"}
    np.testing.assert_array_equal(idx, company_sample_indices(boards, 42))


def test_replicated_company_does_not_create_evidence():
    n = 1000
    s = np.ones(n)
    h = np.zeros(n, dtype=int)
    assert select_threshold(s, h, .1, .1).certified
    result = select_company_threshold(s, h, s, ["same"] * n, .1, .1)
    assert not result.certified
    assert np.isinf(result.threshold)


def test_company_certificate_with_sufficient_independent_units():
    n = 30
    result = select_company_threshold(np.ones(n), np.zeros(n), np.ones(n),
                                      [str(i) for i in range(n)], .1, .1)
    assert result.certified
    assert result.n_accepted == n


def test_mondrian_uses_familywise_budget():
    # 22 zero-error observations pass at delta=.1 but not delta=.05.
    n = 22
    assert select_threshold(np.ones(n), np.zeros(n), .1, .1).certified
    selections = select_mondrian(np.ones(2*n), np.zeros(2*n),
                                 ["basic"]*n+["sensitive"]*n, .1, .1)
    assert not any(x.certified for x in selections.values())


def test_ineligible_fields_do_not_contribute_to_certificate():
    n = 50
    result = select_company_threshold(np.ones(n), np.zeros(n), np.zeros(n),
                                      [str(i) for i in range(n)], .1, .1)
    assert not result.certified


@pytest.mark.parametrize("scores,harms", [([1.1],[0]), ([.9],[2]), ([.9,.8],[0])])
def test_invalid_calibration_inputs(scores, harms):
    with pytest.raises(ValueError):
        select_threshold(scores, harms, .1, .1)


def test_drift_invalid_observation_does_not_mutate_state():
    monitor = HarmMonitor(.1)
    with pytest.raises(ValueError):
        monitor.update(2)
    assert monitor.t == 0
