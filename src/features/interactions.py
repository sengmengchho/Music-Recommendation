"""Build sparse integer play counts from frozen training events (P04.2)."""

from time import monotonic

import numpy as np
from scipy import sparse

from src.features.bundle import event_batches, write_stage
from src.features.mappings import load_mappings
from src.preprocessing.contract import atomic_run


def play_counts(users, items, shape):
    if np.any(users < 0) or np.any(items < 0):
        raise ValueError("Training contains a key missing from the frozen mappings")
    return sparse.coo_matrix(
        (np.ones(len(users), dtype=np.int32), (users, items)), shape=shape,
    ).tocsr()


def build_interactions(frozen, root, manifest, validation, batch_size):
    start = monotonic()
    digest = manifest["files"]["train.parquet"]["sha256"]
    mappings = load_mappings(root, digest)
    expected = validation["splits"]["train"]
    users = np.empty(expected["rows"], dtype=np.int32)
    items = np.empty_like(users)
    offset = 0
    for batch in event_batches(frozen, manifest, "train", ("user_id", "recording_key"), batch_size):
        next_offset = offset + batch.num_rows
        users[offset:next_offset] = mappings.user_indices(batch.column("user_id").to_numpy())
        items[offset:next_offset] = mappings.item_indices(batch.column("recording_key").to_pylist())
        offset = next_offset
    if offset != len(users):
        raise ValueError("Training input has unexpected row count")
    matrix = play_counts(users, items, (len(mappings.users), len(mappings.items)))
    rows, cols = matrix.shape
    event_sum = int(matrix.data.sum(dtype=np.int64))
    if ((rows, cols, matrix.nnz, event_sum)
            != (expected["listeners"], expected["items"], expected["pairs"], expected["rows"])
            or not matrix.has_canonical_format or matrix.data.min() < 1):
        raise ValueError("Sparse interactions disagree with frozen training statistics")
    with atomic_run(root / "interactions") as output:
        sparse.save_npz(output / "play_counts.npz", matrix)
        return write_stage(output, {
            "frozen_train_sha256": digest, "shape": [rows, cols], "nnz": matrix.nnz,
            "event_sum": event_sum, "sparsity": 1 - matrix.nnz / (rows * cols),
            "largest_count": int(matrix.data.max()),
            "csr_bytes": sum(x.nbytes for x in (matrix.data, matrix.indices, matrix.indptr)),
        }, start)
