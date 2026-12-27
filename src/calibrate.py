"""Small-sample confidence calibration (Platt scaling) and calibration metrics."""
from __future__ import annotations

from typing import List, Sequence

import numpy as np
from sklearn.linear_model import LogisticRegression


class PlattCalibrator:
    """Maps a raw path score to a calibrated probability of being correct."""

    def __init__(self) -> None:
        self._clf: LogisticRegression | None = None
        self.n_samples = 0

    def fit(self, scores: Sequence[float], labels: Sequence[int]) -> "PlattCalibrator":
        x = np.asarray(scores, dtype=float).reshape(-1, 1)
        y = np.asarray(labels, dtype=int)
        if len(set(y.tolist())) < 2:
            self._clf = None
        else:
            self._clf = LogisticRegression(C=1.0, max_iter=500).fit(x, y)
        self.n_samples = len(y)
        return self

    def predict(self, score: float) -> float:
        if self._clf is None:
            return float(score)
        return float(self._clf.predict_proba([[score]])[0, 1])

    def predict_many(self, scores: Sequence[float]) -> List[float]:
        return [self.predict(s) for s in scores]


def expected_calibration_error(probs: Sequence[float], labels: Sequence[int],
                               n_bins: int = 10) -> float:
    """ECE: weighted gap between confidence and accuracy across confidence bins."""
    probs = np.asarray(probs, dtype=float)
    labels = np.asarray(labels, dtype=float)
    if len(probs) == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (probs > lo) & (probs <= hi) if i > 0 else (probs >= lo) & (probs <= hi)
        if mask.sum() == 0:
            continue
        conf = probs[mask].mean()
        acc = labels[mask].mean()
        ece += (mask.sum() / len(probs)) * abs(conf - acc)
    return float(ece)


def high_confidence_error_rate(probs: Sequence[float], labels: Sequence[int],
                               threshold: float = 0.8) -> float:
    """Fraction of predictions that are confident but wrong."""
    probs = np.asarray(probs, dtype=float)
    labels = np.asarray(labels, dtype=float)
    mask = probs >= threshold
    if mask.sum() == 0:
        return 0.0
    return float(((labels[mask] == 0).sum()) / mask.sum())


def brier_score(probs: Sequence[float], labels: Sequence[int]) -> float:
    p = np.asarray(probs, dtype=float)
    y = np.asarray(labels, dtype=float)
    return float(np.mean((p - y) ** 2))
