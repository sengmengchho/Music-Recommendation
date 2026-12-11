"""Train-only popularity ranks for repeat and cold-start recommendations."""

from dataclasses import dataclass

import numpy as np
from scipy import sparse

from src.models.bundle import feature
from src.models.contracts import popularity_order


@dataclass
class Popularity:
    scores: np.ndarray

    def score(self, user):
        return self.scores

    def save(self, path):
        np.save(path / "scores.npy", self.scores, allow_pickle=False)
        np.save(path / "fallback_order.npy", popularity_order(self.scores), allow_pickle=False)

    @classmethod
    def load(cls, path):
        return cls(np.load(path / "scores.npy", allow_pickle=False))


def popularity_scores(counts, mode, minimum):
    plays = np.asarray(counts.sum(axis=0)).ravel()
    if mode == "play_count":
        scores = plays.astype(np.float64)
    elif mode == "unique_users":
        scores = np.bincount(counts.indices, minlength=counts.shape[1]).astype(np.float64)
    else:
        raise ValueError("Unsupported popularity score")
    scores[plays < minimum] = -np.inf
    return scores


def prepare(features, manifest, configs, policy):
    counts = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
    minimum = configs["models"]["popularity"]["min_listens"]
    trials = [{"score": mode, "min_listens": minimum} for mode in ("unique_users", "play_count")]

    def build(params):
        return Popularity(popularity_scores(counts, params["score"], params["min_listens"]))

    return build, trials
