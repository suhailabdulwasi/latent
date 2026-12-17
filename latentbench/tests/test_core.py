import numpy as np
from latentbench.rules import predict, hits
from latentbench.values import derive
from latentbench.profiles import sample_profiles
from latentbench.models import ece
from latentbench.annotate import cohen_kappa
from latentbench.evaluate import outcome
from latentbench.data import Example


def test_rules_basic():
    assert predict("LinkedIn Profile") == "linkedin"
    assert predict("Are you a veteran or active member of the United States Armed Forces?") == "eeo_veteran"
    assert predict("Will you now or in the future require sponsorship for a visa?") == "requires_sponsorship"
    assert predict("Why do you want to work at Acme?") == "essay"
    assert predict("zzzz qqqq") is None


def test_file_widget_restricts_rules():
    assert hits("Resume/CV", widget="input_file") == {"resume_file"}


def test_derive_polarity():
    p = sample_profiles(1, 0)[0]
    p.requires_sponsorship = True
    assert derive("requires_sponsorship", p, ["Yes", "No"]) == "Yes"
    p.requires_sponsorship = False
    assert derive("requires_sponsorship", p, ["Yes", "No"]) == "No"
    assert derive("essay", p, []) is None


def test_outcome_semantics():
    p = sample_profiles(1, 0)[0]
    e = Example("b", "x", "", "input_text", (), False, "linkedin", "custom")
    assert outcome("linkedin", "linkedin", e, p) == (True, False)
    assert outcome("github", "linkedin", e, p) == (True, True)
    assert outcome("essay", "linkedin", e, p) == (False, False)       # abstain
    e2 = Example("b", "x", "", "input_text", (), False, "other", "custom")
    assert outcome("linkedin", "other", e2, p) == (True, True)         # filled a human-only field


def test_ece_perfect():
    assert ece(np.array([1.0, 1.0]), np.array([1, 1])) == 0.0


def test_kappa():
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1.0
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
