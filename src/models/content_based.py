"""Sparse cosine from frozen item text vectors and training profiles."""

from dataclasses import dataclass

import numpy as np
from scipy import sparse

from src.features.content import user_profiles
from src.models.bundle import feature
from src.models.contracts import known_user


@dataclass
class ContentBased:
    vectors: sparse.csr_matrix
    profiles: sparse.csr_matrix

    def __post_init__(self):
        if self.vectors.shape[1] != self.profiles.shape[1]:
            raise ValueError("Content vectors and user profiles are not aligned")

    def _cosine(self, profile):
        if profile.nnz == 0:
            return None
        # One feature-axis vector and one catalog-axis score vector per query.
        values = self.vectors @ profile.toarray().ravel()
        values[values <= 0] = -np.inf
        return values

    def score(self, user):
        return self._cosine(self.profiles.getrow(user)) if known_user(user, self.profiles.shape[0]) else None

    def similar(self, item, ranker, n):
        if not known_user(item, self.vectors.shape[0]):
            return ranker.rank(None, n)
        return ranker.rank(self._cosine(self.vectors.getrow(item)), n, exclude=[item])

    def save(self, path):
        sparse.save_npz(path / "user_profiles.npz", self.profiles)

    @classmethod
    def load(cls, path, features, manifest):
        vectors = sparse.load_npz(feature(features, manifest, "content", "item_features.npz"))
        return cls(vectors, sparse.load_npz(path / "user_profiles.npz"))


def prepare(features, manifest, configs, policy):
    vectors = sparse.load_npz(feature(features, manifest, "content", "item_features.npz"))
    log = sparse.load_npz(feature(features, manifest, "weights", "log1p_play_counts.npz"))
    if configs["models"]["content"]["similarity"] != "cosine":
        raise ValueError("Configured content similarity must be cosine")

    def build(params):
        history = log
        if params["profile_weights"] == "binary":
            history = log.copy()
            history.data.fill(1)
        return ContentBased(vectors, user_profiles(history, vectors))

    return build, [{"profile_weights": mode, "similarity": "cosine"} for mode in ("log1p_plays", "binary")]
