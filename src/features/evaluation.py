"""Freeze train-referenced candidate eligibility and holdout relevance (P04.6)."""

from datetime import date
from time import monotonic

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from scipy import sparse

from src.config import CONFIG_DIR
from src.features.bundle import event_batches, load_stage, write_stage
from src.features.mappings import load_mappings
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run, load_preprocessing_config
from src.preprocessing.split import DAY


def aggregate_pairs(batches, burst_start):
    chunks = []
    for batch in batches:
        times = batch.column("timestamp").to_numpy()
        chunks.append(batch.select(("user_id", "recording_key")).append_column(
            "burst", pa.array(((times >= burst_start) & (times < burst_start + DAY)).astype(np.int8)),
        ))
    return pa.Table.from_batches(chunks).group_by(["user_id", "recording_key"], use_threads=False).aggregate([
        ("burst", "count"), ("burst", "sum"),
    ]).sort_by([("user_id", "ascending"), ("recording_key", "ascending")])


def classify_pairs(pairs, mappings, histories):
    users = mappings.user_indices(pairs["user_id"].to_numpy())
    items = mappings.item_indices(pairs["recording_key"].to_pylist())
    warm = (users >= 0) & (items >= 0)
    seen = np.zeros(len(users), dtype=bool)
    seen[warm] = np.asarray(histories[users[warm], items[warm]]).ravel() > 0
    burst = pairs["burst_sum"].to_numpy()
    rest = pairs["burst_count"].to_numpy() - burst
    return pa.table({
        "user_id": pairs["user_id"], "recording_key": pairs["recording_key"],
        "listener_index": users, "catalog_index": items, "prior_training_pair": seen,
        "repeat_allowed_catalog_positive": items >= 0,
        "novel_catalog_positive": (items >= 0) & ~seen,
        "burst_events": burst, "outside_burst_events": rest,
    })


def assert_support(relevance, baseline):
    users = relevance["user_id"].to_numpy()
    warm_listener = relevance["listener_index"].to_numpy() >= 0
    in_catalog = relevance["catalog_index"].to_numpy() >= 0
    novel = relevance["novel_catalog_positive"].to_numpy()
    seen = relevance["prior_training_pair"].to_numpy()
    burst = relevance["burst_events"].to_numpy()
    rest = relevance["outside_burst_events"].to_numpy()
    result = {}
    for scope, counts in (("all", burst + rest), ("burst", burst), ("outside_burst", rest)):
        expected = baseline[scope]
        available = counts > 0
        totals = {"rows": int(counts.sum()), "listeners": int(len(np.unique(users[available])))}
        totals["train_catalog_positive_rows"] = int(counts[in_catalog].sum())
        if (totals["rows"] != expected["rows"]
                or totals["listeners"] != expected["warm_listeners"] + expected["cold_listeners"]
                or totals["train_catalog_positive_rows"] != expected["train_catalog_positive_rows"]):
            raise ValueError("Frozen relevance rows and catalog support disagree")
        for name, mask in (("repeat_allowed", in_catalog), ("repeat", seen), ("novel", novel)):
            covered = available & warm_listener & mask
            totals[name] = {
                "events": int(counts[covered].sum()),
                "unique_listener_item_pairs": int(covered.sum()),
                "listeners": int(len(np.unique(users[covered]))),
            }
            if totals[name] != expected[name]:
                raise ValueError(f"Frozen relevance differs from independently verified {name} support")
        result[scope] = totals
    return result


def query_index(relevance, histories):
    ids = relevance["user_id"].to_numpy()
    users, offsets, lengths = np.unique(ids, return_index=True, return_counts=True)
    mapped = relevance["listener_index"].to_numpy()[offsets]
    history_size = np.zeros(len(users), dtype=np.int32)
    known = mapped >= 0
    history_size[known] = np.diff(histories.indptr)[mapped[known]]
    return pa.table({
        "user_id": users, "listener_index": mapped,
        "history_items": history_size,
        "relevance_offset": offsets.astype(np.int64), "relevance_pairs": lengths.astype(np.int64),
        "repeat_allowed_catalog_pairs": np.add.reduceat(
            relevance["repeat_allowed_catalog_positive"].to_numpy().astype(np.int64), offsets,
        ),
        "novel_catalog_pairs": np.add.reduceat(
            relevance["novel_catalog_positive"].to_numpy().astype(np.int64), offsets,
        ),
    })


def build_evaluation(frozen, root, manifest, validation, batch_size, evaluation):
    start = monotonic()
    settings = evaluation["ranking"]
    if (evaluation["split"]["test_scoring"] != "frozen"
            or settings["relevance"] != "unique_recording_in_held_out_window"
            or settings["candidate_policy"] != "full_eligible_catalog"
            or not all(settings[name] for name in (
                "repeat_allowed", "novel_item_discovery", "exclude_history_for_discovery",
            ))):
        raise ValueError("Evaluation policy disagrees with the approved settings")
    digest = manifest["files"]["train.parquet"]["sha256"]
    mappings = load_mappings(root, digest)
    load_stage(root, "interactions", digest)
    histories = sparse.load_npz(root / "interactions" / "play_counts.npz")
    phase = load_preprocessing_config()
    burst_day = date.fromisoformat(phase["comparison"]["burst_utc_day"])
    burst_start = (burst_day - date(1970, 1, 1)).days * DAY
    stats = {}
    with atomic_run(root / "evaluation") as output:
        for split in ("validation", "test"):
            records = event_batches(frozen, manifest, split, ("user_id", "recording_key", "timestamp"), batch_size)
            relevance = classify_pairs(aggregate_pairs(records, burst_start), mappings, histories)
            stats[split] = assert_support(relevance, validation["splits"][split])
            queries = query_index(relevance, histories)
            pq.write_table(relevance, output / f"{split}_relevance.parquet", compression="zstd")
            pq.write_table(queries, output / f"{split}_queries.parquet", compression="zstd")
            stats[split]["distinct_pairs"] = len(relevance)
            stats[split]["empty_history_queries"] = int(pc.sum(pc.equal(queries["history_items"], 0)).as_py())
            stats[split]["zero_repeat_allowed_queries"] = int(
                pc.sum(pc.equal(queries["repeat_allowed_catalog_pairs"], 0)).as_py()
            )
            stats[split]["zero_novel_queries"] = int(pc.sum(pc.equal(queries["novel_catalog_pairs"], 0)).as_py())
        return write_stage(output, {
            "frozen_train_sha256": digest,
            "holdout_sha256": {split: manifest["files"][f"{split}.parquet"]["sha256"]
                               for split in ("validation", "test")},
            "evaluation_config_sha256": sha256(CONFIG_DIR / "evaluation.yaml"),
            "query_cutoffs_utc": manifest["cutoffs_utc"],
            "history": "frozen_training_interactions",
            "candidate_policy": "all_training_items; discovery excludes listener training history",
            "cold_policy": "preserve all query and relevance records; unseen index -1; no history for cold listeners",
            "relevance": "unique_listener_recording_pair",
            "test_scoring": "frozen",
            "support": stats,
        }, start)
