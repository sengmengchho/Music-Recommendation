"""CPU implicit ALS with finalized observed-confidence values."""

from dataclasses import dataclass

import implicit
from implicit.cpu.als import AlternatingLeastSquares
import numpy as np
from scipy import sparse

from src.models.bundle import feature
from src.models.contracts import known_user
from src.preprocessing.finalize import read_json


def confidence_from_log(log, scale):
    if scale <= 0 or not np.isfinite(scale):
        raise ValueError("Confidence scale must be finite and positive")
    result = log.astype(np.float32, copy=True)
    result.data *= scale
    result.data += 1
    if not np.isfinite(result.data).all() or np.any(result.data <= 1):
        raise ValueError("Observed confidence is invalid")
    return result


@dataclass
class ALS:
    users: np.ndarray
    items: np.ndarray

    def __post_init__(self):
        if (self.users.ndim != 2 or self.items.ndim != 2 or self.users.shape[1] != self.items.shape[1]
                or not np.isfinite(self.users).all() or not np.isfinite(self.items).all()):
            raise ValueError("ALS factors are not aligned and finite")

    def score(self, user):
        if not known_user(user, len(self.users)) or not np.any(self.users[user]):
            return None
        return self.items @ self.users[user]

    def save(self, path):
        np.save(path / "user_factors.npy", self.users, allow_pickle=False)
        np.save(path / "item_factors.npy", self.items, allow_pickle=False)

    @classmethod
    def load(cls, path):
        return cls(np.load(path / "user_factors.npy", mmap_mode="r", allow_pickle=False),
                   np.load(path / "item_factors.npy", mmap_mode="r", allow_pickle=False))


def prepare(features, manifest, configs, policy):
    cfg = configs["models"]["als"]
    settings = policy["als"]
    log = sparse.load_npz(feature(features, manifest, "weights", "log1p_play_counts.npz"))
    approved = sparse.load_npz(feature(features, manifest, "weights", "als_confidence.npz"))
    stage = read_json(features / "weights" / "manifest.json")
    if (cfg["use_gpu"] or cfg["confidence_input"] != "log1p_play_count"
            or implicit.__version__ != stage["implicit_version"] or stage["implicit_estimator_alpha"] != 1
            or stage["alpha_in_formula"] != cfg["alpha"]
            or not np.array_equal(approved.indices, log.indices)
            or not np.array_equal(approved.indptr, log.indptr)
            or not np.allclose(approved.data, confidence_from_log(log, cfg["alpha"]).data, rtol=1e-6)):
        raise ValueError("Installed ALS or saved observed confidence differs from Phase 04")

    def build(params):
        scale = params["confidence_scale"]
        confidence = approved if scale == cfg["alpha"] else confidence_from_log(log, scale)
        estimator = AlternatingLeastSquares(
            factors=params["factors"], regularization=params["regularization"], iterations=params["iterations"],
            alpha=1.0, random_state=params["random_state"], num_threads=params["num_threads"],
            use_cg=True, dtype=np.float32,
        )
        estimator.fit(confidence, show_progress=False)
        if (estimator.user_factors.shape != (log.shape[0], params["factors"])
                or estimator.item_factors.shape != (log.shape[1], params["factors"])):
            raise ValueError("ALS estimator transposed or misaligned the frozen train matrix")
        return ALS(estimator.user_factors, estimator.item_factors)

    trials = [{**trial, "random_state": cfg["random_state"], "num_threads": settings["threads"],
               "estimator_alpha": 1.0, "use_cg": True, "implicit_version": implicit.__version__,
               "confidence": "1 + confidence_scale * log1p(training_play_count)"}
              for trial in settings["trials"]]
    return build, trials
