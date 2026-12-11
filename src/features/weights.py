"""Sparse log-play and finalized positive ALS confidence inputs (P04.3)."""

from time import monotonic

import implicit
import numpy as np
from scipy import sparse

from src.config import CONFIG_DIR
from src.features.bundle import load_stage, write_stage
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run


def sparse_weights(counts, alpha):
    if (not sparse.isspmatrix_csr(counts) or not counts.has_canonical_format
            or not np.isfinite(alpha) or alpha <= 0
            or np.any(~np.isfinite(counts.data)) or np.any(counts.data < 1)):
        raise ValueError("Expected canonical positive counts and finite positive alpha")
    log_plays = counts.astype(np.float32)
    np.log1p(log_plays.data, out=log_plays.data)
    confidence = log_plays.copy()
    confidence.data *= alpha
    confidence.data += 1
    if not np.isfinite(confidence.data).all():
        raise ValueError("Confidence values exceed float32 range")
    return log_plays, confidence


def build_weights(frozen, root, manifest, validation, batch_size, models):
    start = monotonic()
    digest = manifest["files"]["train.parquet"]["sha256"]
    observed = load_stage(root, "interactions", digest)
    alpha = models["als"]["alpha"]
    if models["als"]["confidence_input"] != "log1p_play_count":
        raise ValueError("Configured ALS confidence input must be log1p_play_count")
    counts = sparse.load_npz(root / "interactions" / "play_counts.npz")
    log, confidence = sparse_weights(counts, alpha)
    with atomic_run(root / "weights") as output:
        sparse.save_npz(output / "log1p_play_counts.npz", log)
        sparse.save_npz(output / "als_confidence.npz", confidence)
        return write_stage(output, {
            "frozen_train_sha256": digest, "shape": observed["shape"], "nnz": observed["nnz"],
            "alpha_in_formula": alpha, "implicit_estimator_alpha": 1.0,
            "implicit_version": implicit.__version__, "models_config_sha256": sha256(CONFIG_DIR / "models.yaml"),
            "confidence_min": float(confidence.data.min()), "confidence_max": float(confidence.data.max()),
            "log_min": float(log.data.min()), "log_max": float(log.data.max()),
        }, start)
