"""Tier 1: TF-IDF logistic regression with rule-hit features, plus temperature
scaling. The model sees label, description, widget type and options only."""
from __future__ import annotations

import numpy as np
from scipy import sparse
from scipy.optimize import minimize_scalar
from scipy.special import logsumexp, softmax
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .data import Example
from .rules import RULE_TYPES, hits
from .values import norm

WIDGETS = ["input_text", "textarea", "input_file", "multi_value_single_select", "multi_value_multi_select"]


class Featurizer:
    def __init__(self, use_rules: bool = True):
        self.use_rules = use_rules
        self._active = []
        self.word = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)
        self.opt = TfidfVectorizer(ngram_range=(1, 1), min_df=2, sublinear_tf=True)

    @staticmethod
    def _label(e: Example) -> str:
        return norm(e.label + " " + e.description)

    @staticmethod
    def _opts(e: Example) -> str:
        return norm(" ".join(e.options[:12]))

    def _dense(self, X: list[Example]) -> sparse.csr_matrix:
        rows = []
        for e in X:
            v = [1.0 if e.ftype == w else 0.0 for w in WIDGETS]
            v.append(min(len(e.options), 20) / 20)
            if self.use_rules:
                h = hits(e.label, e.description, e.ftype, e.options)
                v += [1.0 if t in h else 0.0 for t in RULE_TYPES]
            rows.append(v)
        return sparse.csr_matrix(np.array(rows))

    def fit_transform(self, X):
        self._active = []
        matrices = []
        for vectorizer, accessor in ((self.word, self._label), (self.char, self._label), (self.opt, self._opts)):
            try:
                matrix = vectorizer.fit_transform(map(accessor, X))
            except ValueError as exc:
                if not any(msg in str(exc) for msg in ("empty vocabulary", "After pruning", "max_df corresponds to < documents than min_df")):
                    raise
                continue
            self._active.append((vectorizer, accessor))
            matrices.append(matrix)
        return sparse.hstack([*matrices, self._dense(X)]).tocsr()

    def transform(self, X):
        return sparse.hstack([*(v.transform(map(f, X)) for v, f in self._active),
                              self._dense(X)]).tocsr()


class TypeClassifier:
    def __init__(self, use_rules: bool = True, C: float = 20.0):
        self.f = Featurizer(use_rules)
        self.clf = LogisticRegression(C=C, max_iter=3000)
        self.T = 1.0

    def fit(self, X: list[Example]):
        if not X:
            raise ValueError("cannot fit an empty training set")
        labels = [e.gold for e in X]
        self.classes_ = sorted(set(labels))
        self._constant = len(self.classes_) == 1
        if not self._constant:
            self.clf.fit(self.f.fit_transform(X), labels)
            self.classes_ = list(self.clf.classes_)
        return self

    def logits(self, X: list[Example]) -> np.ndarray:
        if self._constant:
            return np.zeros((len(X), 1))
        z = self.clf.decision_function(self.f.transform(X))
        # sklearn's binary decision function is a single log-odds column.
        return np.column_stack([np.zeros_like(z), z]) if z.ndim == 1 else z

    def proba(self, X, calibrated: bool = True) -> np.ndarray:
        z = self.logits(X)
        return softmax(z / (self.T if calibrated else 1.0), axis=1)

    def fit_temperature(self, logits: np.ndarray, y: list[str]):
        idx = np.array([self.classes_.index(t) if t in self.classes_ else -1 for t in y])
        keep = idx >= 0
        z, i = logits[keep], idx[keep]

        def nll(T):
            return -np.mean(z[np.arange(len(i)), i] / T - logsumexp(z / T, axis=1))
        if len(i) and len(self.classes_) > 1:
            self.T = float(minimize_scalar(nll, bounds=(0.05, 20), method="bounded").x)
        else:
            self.T = 1.0
        return self

    def predict(self, X, calibrated: bool = True):
        p = self.proba(X, calibrated)
        j = p.argmax(1)
        return [self.classes_[k] for k in j], p.max(1)


def ece(conf: np.ndarray, correct: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error with equal-width bins."""
    conf, correct = np.asarray(conf), np.asarray(correct, float)
    edges = np.linspace(0, 1, bins + 1)
    tot = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            tot += m.mean() * abs(conf[m].mean() - correct[m].mean())
    return float(tot)


class LatentSemanticFeatures(Featurizer):
    """Train-only latent semantic analysis, an inexpensive embedding baseline.

    SVD learns co-occurrence directions from the training vocabulary, not
    pretrained language semantics. No network access or external model.
    """
    def __init__(self, dimensions=64):
        super().__init__(use_rules=False)
        self.dimensions = dimensions

    def fit_transform(self, X):
        from sklearn.decomposition import TruncatedSVD
        from sklearn.preprocessing import normalize
        raw = super().fit_transform(X)
        k = min(self.dimensions, raw.shape[0]-1, raw.shape[1]-1)
        self.svd = TruncatedSVD(n_components=k, random_state=0) if k >= 2 else None
        if self.svd is None:
            return raw
        return normalize(self.svd.fit_transform(raw))

    def transform(self, X):
        from sklearn.preprocessing import normalize
        raw = super().transform(X)
        return raw if self.svd is None else normalize(self.svd.transform(raw))


class SemanticClassifier(TypeClassifier):
    """Fixed LSA + logistic head; dimensions and C prespecified."""
    def __init__(self):
        super().__init__(use_rules=False, C=20.)
        self.f = LatentSemanticFeatures(dimensions=64)
