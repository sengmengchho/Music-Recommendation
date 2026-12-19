"""Experimental seed and prefix scoring on a supplied as-of training catalog."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from unicodedata import normalize

import numpy as np
from scipy import sparse

from src.features.mappings import lookup
from src.models.contracts import Ranking, RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


@dataclass(frozen=True)
class Observation:
    key: str
    available_at: int  # UTC epoch seconds


@dataclass(frozen=True)
class ColdResult:
    ranking: Ranking
    prefix_size: int
    unknown_recordings: int
    artist_status: str
    source_sizes: tuple[int, int, int, int]
    active_weights: tuple[float, ...] | None

    @property
    def fallback_count(self):
        return len(self.ranking.items) - self.ranking.native_count


def normalized_credit(credit):
    return " ".join(normalize("NFKC", credit).casefold().split())


def credit_items(artist, rows, limit):
    """Resolve a whole display credit, rejecting collisions between distinct credits."""
    name = normalized_credit(artist)
    if not name:
        return "unknown", ()
    label, items = None, []
    for index, value in rows:
        if value and normalized_credit(value) == name:
            value = value.strip()
            if label is not None and value != label:
                return "ambiguous", ()
            label = value
            # Inputs are unique item indices in ascending catalog order.
            if len(items) < limit:
                items.append(index)
    return ("resolved", tuple(items)) if items else ("unknown", ())


@dataclass
class ColdStart:
    items: np.ndarray
    vectors: sparse.csr_matrix
    supported_items: np.ndarray
    neighbors: sparse.csr_matrix
    popularity_scores: np.ndarray
    policy: RankingPolicy
    fusion: Fusion
    fit_before: int
    head_limit: int
    artist_limit: int
    artist_catalog: Callable[[], Iterable[tuple[int, str | None]]]

    def __post_init__(self):
        size = len(self.items)
        support = self.supported_items
        if (not sparse.isspmatrix_csr(self.vectors) or not sparse.isspmatrix_csr(self.neighbors)
                or self.vectors.shape[0] != size or self.neighbors.shape != (len(support), len(support))
                or self.popularity_scores.shape != (size,) or len(self.policy.popularity_order) != size
                or np.any(support < 0) or np.any(support >= size)
                or np.any(support[1:] <= support[:-1]) or np.any(self.items[1:] <= self.items[:-1])
                or not 1 <= self.head_limit <= 256 or self.artist_limit < 1):
            raise ValueError("Invalid or misaligned cold-start training artifacts")

    def _content(self, indices):
        if not len(indices):
            return None
        rows = self.vectors[list(indices)]
        weights = sparse.csr_matrix(np.ones((1, len(indices)), dtype=np.float32))
        profile = weights @ rows
        norm = sparse.linalg.norm(profile)
        if not norm:
            return None
        # One feature-axis vector and one catalog-axis vector, as in ContentBased.
        scores = self.vectors @ (profile.toarray().ravel() / norm)
        scores[scores <= 0] = -np.inf
        return scores

    def _knn(self, indices):
        mapped = lookup(self.supported_items, np.asarray(indices, dtype=np.int32))
        mapped = mapped[mapped >= 0]
        if not len(mapped):
            return None
        weights = sparse.csr_matrix(np.ones((1, len(mapped)), dtype=np.float32))
        signal = weights @ self.neighbors[mapped]
        if not signal.nnz:
            return None
        scores = np.full(len(self.items), -np.inf, dtype=np.float32)
        scores[self.supported_items[signal.indices]] = signal.data
        scores[scores <= 0] = -np.inf
        return scores

    def recommend(self, *, query_at, route, protocol, k, history=(), seeds=(), prefix_size=1,
                  artist_seed=None):
        """Score an approved context. All observation times must precede the query."""
        routes = ("popularity", "item_knn", "content_track", "content_artist",
                  "few_knn", "few_content", "hybrid")
        if (route not in routes or protocol not in ("repeat_allowed", "novel")
                or prefix_size not in (1, 3, 5) or not 0 <= k <= self.head_limit):
            raise ValueError("Unsupported cold-start request")
        if query_at < self.fit_before:
            raise ValueError("The training artifact cutoff is later than query time")
        history, seeds = tuple(history), tuple(seeds)
        observations = (*history, *seeds, *((artist_seed,) if artist_seed is not None else ()))
        if any(event.available_at >= query_at for event in observations):
            raise ValueError("Observations must be available strictly before query time")

        keys = tuple(dict.fromkeys(event.key for event in (*history, *seeds)))
        # Canonical recording keys use ASCII. Treat malformed text as unknown.
        ascii_keys = tuple(key for key in keys if key.isascii())
        indices = dict.fromkeys(keys, -1)
        indices.update(zip(ascii_keys, lookup(self.items, np.asarray(ascii_keys, dtype="S")), strict=True))
        ordered = sorted(history, key=lambda row: (row.available_at, row.key))
        prefix = tuple(dict.fromkeys(indices[event.key] for event in ordered if indices[event.key] >= 0))
        prefix = prefix[:prefix_size]
        known_seeds = tuple(dict.fromkeys(indices[event.key] for event in seeds if indices[event.key] >= 0))
        excluded = (*prefix, *known_seeds) if protocol == "novel" else ()
        context = tuple(dict.fromkeys((*prefix, *known_seeds)))
        artist_status, artist_indices = ("absent", ())
        if route == "content_artist" and artist_seed is not None:
            artist_status, artist_indices = credit_items(artist_seed.key, self.artist_catalog(), self.artist_limit)
            if any(index < 0 or index >= len(self.items) for index in artist_indices):
                raise ValueError("Artist credit item outside training catalog")

        content = self._content({
            "content_track": known_seeds, "content_artist": artist_indices,
            "few_content": prefix, "hybrid": context,
        }.get(route, ()))
        knn = self._knn({"item_knn": known_seeds, "few_knn": prefix, "hybrid": context}.get(route, ()))
        popularity = self.popularity_scores if route == "hybrid" and context else None
        heads = tuple(retrieve_head(scores, self.head_limit, excluded)
                      for scores in (popularity, content, knn, None))
        active = None
        if route == "hybrid":
            active = self.fusion.active_weights(heads, len(context))
            scores = self.fusion.score(heads, len(context), len(self.items))
        else:
            scores = content if content is not None else knn
        ranking = self.policy.rank(scores, k, exclude=excluded)
        return ColdResult(ranking, len(prefix), sum(index < 0 for index in indices.values()),
                          artist_status, tuple(len(head.indices) for head in heads),
                          None if active is None else tuple(active))
