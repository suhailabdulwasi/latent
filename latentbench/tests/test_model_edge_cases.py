import numpy as np
from latentbench.data import Example
from latentbench.models import TypeClassifier

def example(label, gold):
    return Example("board", label, "", "input_text", (), True, gold, "custom")

def test_binary_no_options():
    data = [example("First name", "first_name"), example("Last name", "last_name")] * 3
    model = TypeClassifier(False).fit(data)
    p = model.proba(data)
    assert p.shape == (6, 2)
    np.testing.assert_allclose(p.sum(axis=1), 1)
    np.testing.assert_allclose(p, model.clf.predict_proba(model.f.transform(data)))

def test_singleton_fold():
    data = [example("Email", "email")]
    model = TypeClassifier(False).fit(data)
    assert model.predict(data) == (["email"], np.array([1.]))
    model.fit_temperature(model.logits(data), ["email"])
    assert model.T == 1.
