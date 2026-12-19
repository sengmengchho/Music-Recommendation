"""Read-only Stage A adapter for the approved frozen training artifacts."""

import numpy as np
import pyarrow.parquet as pq
from scipy import sparse

from src.config import CONFIG_DIR, load_yaml, split_cutoff_seconds
from src.evaluation.hybrid_validation import approved_inputs
from src.features.mappings import load_mappings
from src.models.bundle import feature
from src.models.cold_start import ColdStart
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion


def load_frozen_cold_start():
    settings = load_yaml(CONFIG_DIR / "cold_start_experiment.yaml")
    configs, hybrid, features, models, manifest, _, _, _ = approved_inputs()
    reference = next(row for row in hybrid["trials"] if row["name"] == settings["reference"])
    if settings["candidate_head_limit"] != reference.get("candidate_limit", hybrid["candidate_limit"]):
        raise ValueError("Cold-start configuration differs from frozen head limit")

    catalog = feature(features, manifest, "catalog", "items.parquet")

    def artist_catalog():
        with pq.ParquetFile(catalog) as source:
            for batch in source.iter_batches(columns=["item_index", "artist"], batch_size=50000):
                yield from zip(batch.column(0).to_numpy(), batch.column(1).to_pylist(), strict=True)

    mapping = load_mappings(features, manifest["frozen_train_sha256"])
    vectors = sparse.load_npz(feature(features, manifest, "content", "item_features.npz"))
    knn = models / "item_knn"
    popularity = models / "popularity"
    return ColdStart(
        mapping.items, vectors, np.load(knn / "supported_items.npy", allow_pickle=False),
        sparse.load_npz(knn / "neighbors.npz"), np.load(popularity / "scores.npy", allow_pickle=False),
        RankingPolicy(np.load(popularity / "fallback_order.npy", allow_pickle=False)),
        Fusion(reference["normalizer"], reference["weights"], reference["short_weights"],
               reference["short_history_max"]),
        split_cutoff_seconds(configs["data"])[0], settings["candidate_head_limit"],
        settings["artist_credit_item_limit"], artist_catalog,
    )
