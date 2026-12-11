"""Bounded candidate fusion with training-history adaptive weights."""

from dataclasses import dataclass

import numpy as np

from src.models.contracts import top_scores


SOURCES = ("popularity", "content_based", "item_knn", "als")
NORMALIZERS = ("minmax", "reciprocal_rank")


@dataclass(frozen=True)
class Head:
    indices: np.ndarray
    scores: np.ndarray


def retrieve_head(scores: np.ndarray | None, limit: int, exclude=()) -> Head:
    if limit < 1:
        raise ValueError("Candidate limit must be positive")
    if scores is None:
        return Head(np.empty(0, dtype=np.int32), np.empty(0, dtype=np.float64))
    if scores.ndim != 1:
        raise ValueError("A source must score one catalog vector at a time")
    eligible = np.isfinite(scores)
    excluded = np.asarray(exclude, dtype=np.int64)
    eligible[excluded[(excluded >= 0) & (excluded < len(scores))]] = False
    ids = top_scores(scores, np.flatnonzero(eligible), limit).astype(np.int32)
    return Head(ids, scores[ids].astype(np.float64))


def normalize_head(scores: np.ndarray, method: str) -> np.ndarray:
    if method not in NORMALIZERS:
        raise ValueError("Unknown hybrid score normalization")
    if not len(scores):
        return scores
    if method == "reciprocal_rank":
        return 1 / (1 + np.arange(len(scores), dtype=np.float64))
    low, high = scores[-1], scores[0]
    return (scores - low) / (high - low) if high > low else np.ones_like(scores)


def _weights(values) -> tuple[float, ...]:
    array = np.asarray(values, dtype=np.float64)
    if (array.shape != (len(SOURCES),) or not np.isfinite(array).all()
            or (array < 0).any() or not np.isclose(array.sum(), 1, atol=1e-9, rtol=0)):
        raise ValueError("Hybrid weights must be finite, nonnegative and sum to one")
    return tuple(map(float, array))


@dataclass(frozen=True)
class Fusion:
    normalizer: str
    weights: tuple[float, ...]
    short_weights: tuple[float, ...] | None = None
    short_history_max: int = 0

    def __post_init__(self):
        if (self.normalizer not in NORMALIZERS or self.short_history_max < 0
                or (self.short_weights is None) != (self.short_history_max == 0)):
            raise ValueError("Invalid hybrid normalization or adaptive threshold")
        object.__setattr__(self, "weights", _weights(self.weights))
        if self.short_weights is not None:
            object.__setattr__(self, "short_weights", _weights(self.short_weights))

    def active_weights(self, heads, history_size):
        if len(heads) != len(SOURCES):
            raise ValueError("Expected one candidate head per source")
        raw = self.short_weights if self.short_weights is not None and history_size <= self.short_history_max else self.weights
        active = np.array([weight if len(head.indices) else 0.0
                           for weight, head in zip(raw, heads, strict=True)])
        if history_size == 0 or active[1:].sum() == 0:
            return None
        return active / active.sum()

    def score(self, heads, history_size, catalog_size):
        active = self.active_weights(heads, history_size)
        if active is None:
            return None
        scores = np.zeros(catalog_size, dtype=np.float64)
        for weight, head in zip(active, heads, strict=True):
            if weight:
                scores[head.indices] += weight * normalize_head(head.scores, self.normalizer)
        scores[scores <= 0] = -np.inf
        return scores
