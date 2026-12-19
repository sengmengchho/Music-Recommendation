"""Decode only verified in-memory buffers inside the restricted worker."""
import json
import numpy as np
import pyarrow.parquet as pq
from scipy import sparse

from src.evaluation.benchmark import Query
from src.evaluation.novel_discovery import pairing_key, require_paired
from src.models.als import ALS
from src.models.content_based import ContentBased
from src.models.contracts import RankingPolicy
from src.models.item_knn import ItemKNN
from src.models.popularity import Popularity

FEATURE = "features-v1/"
MODEL = "models-v1/"
NEEDED = {
    FEATURE + name for name in (
        "manifest.json", "catalog/items.parquet", "mappings/users.parquet", "mappings/items.parquet",
        "content/item_features.npz", "interactions/play_counts.npz", "weights/log1p_play_counts.npz",
        "evaluation/validation_queries.parquet", "evaluation/validation_relevance.parquet")
} | {
    MODEL + name for name in (
        "als/item_factors.npy", "als/user_factors.npy", "content_based/user_profiles.npz",
        "item_knn/neighbors.npz", "item_knn/supported_items.npy", "popularity/scores.npy",
        "popularity/fallback_order.npy")
}


def table(stream):
    with pq.ParquetFile(stream, pre_buffer=False) as reader:
        return reader.read(use_threads=False)


def validate_cutoff(manifest, train_sha):
    if (manifest["phase03_cutoffs_utc"] != {"validation_start_utc": "2026-11-03T00:00:00Z",
                                          "test_start_utc": "2026-11-17T00:00:00Z"}
            or manifest["fit_split"] != "train" or manifest["frozen_train_sha256"] != train_sha):
        raise ValueError("Training cutoff or history lineage changed")


def queries(index, relevance, users, items, counts):
    records = []
    cursor = 0
    for row in index:
        uid = row["user_id"]
        listener = users.get(uid, -1)
        length = row["relevance_pairs"]
        if (length < 1 or row["relevance_offset"] != cursor or listener != row["listener_index"]
                or cursor + length > len(relevance)):
            raise ValueError("Query identity or span mismatch")
        history = counts.getrow(listener).indices if listener >= 0 else np.empty(0, dtype=np.int32)
        history.flags.writeable = False
        seen = set(history)
        keys, relevant = set(), set()
        for pair in relevance[cursor:cursor + length]:
            key, item = pair["recording_key"], pair["catalog_index"]
            if (pair["user_id"] != uid or pair["listener_index"] != listener or key in keys
                    or item < -1 or item >= len(items) or (item >= 0 and items[item].as_py() != key)
                    or pair["prior_training_pair"] != (item in seen)
                    or pair["repeat_allowed_catalog_positive"] != (item >= 0)
                    or pair["novel_catalog_positive"] != (item >= 0 and item not in seen)):
                raise ValueError("Invalid validation pair")
            keys.add(key)
            if item >= 0:
                relevant.add(item)
        novel = relevant - seen
        if (row["history_items"], row["repeat_allowed_catalog_pairs"], row["novel_catalog_pairs"]) != (
                len(history), len(relevant), len(novel)):
            raise ValueError("Relevance denominator mismatch")
        query = Query(listener, history, frozenset(relevant), frozenset(novel), length - len(relevant))
        records.append((str(uid), query))
        cursor += length
    if cursor != len(relevance):
        raise ValueError("Missing listener span")
    keys = [pairing_key(*record) for record in records]
    require_paired(keys, keys)
    return records


def decode(inputs, pins):
    def feature(name):
        return inputs.take(FEATURE + name)

    def array(name):
        return np.load(inputs.take(MODEL + name), allow_pickle=False)

    validate_cutoff(json.load(feature("manifest.json")), pins["splits-v1/train.parquet"])
    counts = sparse.load_npz(feature("interactions/play_counts.npz"))
    users = {r["user_id"]: r["index"] for r in table(feature("mappings/users.parquet")).to_pylist()}
    items = table(feature("mappings/items.parquet"))
    if len(users) != counts.shape[0] or not np.array_equal(items["index"].to_numpy(), np.arange(counts.shape[1])):
        raise ValueError("Catalog or listener mapping mismatch")
    records = queries(table(feature("evaluation/validation_queries.parquet")).to_pylist(),
                      table(feature("evaluation/validation_relevance.parquet")).to_pylist(),
                      users, items["recording_key"], counts)
    plays = np.asarray(counts.sum(axis=0)).ravel()
    del counts, items
    catalog = array("item_knn/supported_items.npy")
    histories = sparse.load_npz(feature("weights/log1p_play_counts.npz"))
    sources = (
        Popularity(array("popularity/scores.npy")),
        ContentBased(sparse.load_npz(feature("content/item_features.npz")),
                     sparse.load_npz(inputs.take(MODEL + "content_based/user_profiles.npz"))),
        ItemKNN(catalog, sparse.load_npz(inputs.take(MODEL + "item_knn/neighbors.npz")),
                histories[:, catalog], histories.shape[1]),
        ALS(array("als/user_factors.npy"), array("als/item_factors.npy")),
    )
    return records, sources, RankingPolicy(array("popularity/fallback_order.npy")), plays, feature("catalog/items.parquet")


def artist_credits(stream, wanted):
    result = {}
    with pq.ParquetFile(stream, pre_buffer=False) as reader:
        for batch in reader.iter_batches(columns=["item_index", "artist"], use_threads=False):
            for offset, item in enumerate(batch.column(0).to_numpy()):
                if item in wanted:
                    raw = batch.column(1)[offset].as_py()
                    if raw and raw.strip():
                        result[int(item)] = " ".join(raw.casefold().split())
    return result
