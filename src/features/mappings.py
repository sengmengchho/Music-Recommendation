"""Deterministic training-only index and inverse mappings (P04.1)."""

from dataclasses import dataclass
from time import monotonic

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.features.bundle import event_batches, load_stage, write_stage
from src.preprocessing.contract import atomic_run


def lookup(ordered: np.ndarray, values: np.ndarray) -> np.ndarray:
    positions = np.searchsorted(ordered, values)
    output = np.full(len(positions), -1, dtype=np.int32)
    inside = np.flatnonzero(positions < len(ordered))
    matches = inside[ordered[positions[inside]] == values[inside]]
    output[matches] = positions[matches]
    return output


@dataclass(frozen=True)
class Mappings:
    users: np.ndarray
    items: np.ndarray

    def user_indices(self, values):
        return lookup(self.users, np.asarray(values, dtype=np.int64))

    def item_indices(self, values):
        return lookup(self.items, np.asarray(values, dtype="S"))


def _write_mapping(path, name, values, arrow_type):
    pq.write_table(pa.table({
        "index": pa.array(np.arange(len(values), dtype=np.int32)),
        name: pa.array(values, type=arrow_type),
    }), path, compression="zstd")


def _load_mapping(path, name, dtype):
    table = pq.read_table(path)
    values = np.asarray(table[name].to_pylist(), dtype=dtype)
    if (not np.array_equal(table["index"].to_numpy(), np.arange(len(values)))
            or np.any(values[1:] <= values[:-1])):
        raise ValueError(f"Invalid or nondeterministic {name} mapping")
    return values


def load_mappings(root, digest):
    load_stage(root, "mappings", digest)
    directory = root / "mappings"
    return Mappings(
        _load_mapping(directory / "users.parquet", "user_id", np.int64),
        _load_mapping(directory / "items.parquet", "recording_key", "S"),
    )


def build_mappings(frozen, root, manifest, validation, batch_size):
    start = monotonic()
    users, items = set(), set()
    rows = 0
    for batch in event_batches(frozen, manifest, "train", ("user_id", "recording_key"), batch_size):
        users.update(pc.unique(batch.column("user_id")).to_pylist())
        items.update(pc.unique(batch.column("recording_key")).to_pylist())
        rows += batch.num_rows
    baseline = validation["splits"]["train"]
    if (rows, len(users), len(items)) != (baseline["rows"], baseline["listeners"], baseline["items"]):
        raise ValueError("Training mapping cardinality disagrees with the frozen split")
    with atomic_run(root / "mappings") as output:
        _write_mapping(output / "users.parquet", "user_id", sorted(users), pa.int64())
        _write_mapping(output / "items.parquet", "recording_key", sorted(items), pa.large_string())
        return write_stage(output, {
            "frozen_train_sha256": manifest["files"]["train.parquet"]["sha256"],
            "fit_split": "train", "users": len(users), "items": len(items), "rows": rows,
            "unseen_index": -1,
        }, start)
