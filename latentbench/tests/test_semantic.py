import numpy as np
from latentbench.data import Example
from latentbench.models import SemanticClassifier
from latentbench.evaluate import _oof_logits

def examples():
    return [Example(str(i), label, "", "input_text", (), True, gold, "custom")
            for i in range(4) for label,gold in
            [("Email address", "email"), ("First given name", "first_name"),
             ("Family surname", "last_name")]]

def test_semantic_probabilities_and_grouped_calibration():
    train = examples()
    model, z = _oof_logits(train, False, 0, factory=SemanticClassifier)
    assert z.shape == (12, 3)
    assert np.isfinite(z).all()
    model.fit_temperature(z, [e.gold for e in train])
    np.testing.assert_allclose(model.proba(train).sum(axis=1), 1)
    assert model.T > 0

def test_transform_does_not_refit_training_embedding():
    model = SemanticClassifier().fit(examples())
    before = model.f.svd.components_.copy()
    test = [Example("unseen", "novelword", "", "input_text", (), True, "email", "custom")]
    assert np.isfinite(model.proba(test)).all()
    np.testing.assert_array_equal(before, model.f.svd.components_)
    assert "novelword" not in model.f.word.vocabulary_
