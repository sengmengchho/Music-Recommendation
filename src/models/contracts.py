"""Shared index, fallback and deterministic full-catalog top-N policy."""

from dataclasses import dataclass
from typing import Protocol

import numpy as np


class Scorer(Protocol):
    """One score per training item, with nonfinite entries for unsupported items."""

    def score(self, user: int) -> np.ndarray | None: ...


@dataclass(frozen=True)
class Ranking:
    items: np.ndarray
    native_count: int


def top_scores(scores: np.ndarray, indices: np.ndarray, n: int) -> np.ndarray:
    """Descending score, then ascending catalog index, including at ties on the K boundary."""
    if n <= 0 or not len(indices):
        return indices[:0]
    values = scores[indices]
    if len(indices) > n:
        boundary = np.partition(values, len(values) - n)[len(values) - n]
        greater = indices[values > boundary]
        ties = indices[values == boundary]
        ties = np.sort(ties)[:n - len(greater)]
        indices = np.concatenate((greater, ties))
    return indices[np.lexsort((indices, -scores[indices]))]


@dataclass
class RankingPolicy:
    popularity_order: np.ndarray

    def __post_init__(self):
        order = self.popularity_order
        if (order.ndim != 1 or not np.issubdtype(order.dtype, np.integer)
                or len(np.unique(order)) != len(order)
                or (len(order) and (order.min() != 0 or order.max() != len(order) - 1))):
            raise ValueError("Fallback order must contain every catalog index once")

    def rank(self, scores: np.ndarray | None, n: int, *, exclude=(), candidates=None) -> Ranking:
        size = len(self.popularity_order)
        if n < 0:
            raise ValueError("Recommendation length must be nonnegative")
        eligible = np.full(size, candidates is None, dtype=bool)
        if candidates is not None:
            subset = np.asarray(candidates, dtype=np.int64)
            eligible[subset[(subset >= 0) & (subset < size)]] = True
        excluded = np.asarray(exclude, dtype=np.int64)
        eligible[excluded[(excluded >= 0) & (excluded < size)]] = False
        if scores is None or n == 0:
            native = np.empty(0, dtype=np.int32)
        else:
            if scores.shape != (size,):
                raise ValueError("Score vector must match training catalog dimensions")
            native = top_scores(scores, np.flatnonzero(eligible & np.isfinite(scores)), n)
        k = len(native)
        if k < n:
            eligible[native] = False
            ranked = self.popularity_order[eligible[self.popularity_order]][:n-k]
            native = np.concatenate((native, ranked))
        return Ranking(native, k)


def known_user(user: int, count: int) -> bool:
    return 0 <= user < count


def popularity_order(scores: np.ndarray) -> np.ndarray:
    return np.lexsort((np.arange(len(scores)), -scores)).astype(np.int32)
