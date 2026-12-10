"""Exact duplicate checks keep genuine repeats and ambiguous recording identities."""

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from src.preprocessing.contract import reconciled_counts, write_json
from src.preprocessing.deduplicate import confirm_duplicates, deduplicate, event_hashes, iter_retained


def test_exact_matches_only_across_batches_and_files():
    first = pa.record_batch({
        "source_row": [8, 9, 10],
        "user_id": [1, 1, 1],
        "timestamp": [100, 101, 100],
        "recording_msid": ["x", "x", "x"],
        "recording_mbid": ["a", "a", "b"],
    })
    other = pa.record_batch({
        "source_row": [0, 1],
        "user_id": [1, 2],
        "timestamp": [100, 100],
        "recording_msid": ["x", "x"],
        "recording_mbid": ["a", "a"],
    })
    # Deliberately send everything through the equality check, as if all hashes collided.
    possible = np.unique(np.concatenate([event_hashes(first), event_hashes(other)]))
    seen = set()
    assert confirm_duplicates([first], possible, seen) == []
    assert confirm_duplicates([other], possible, seen) == [0]


def test_deduplication_ledger_preserves_metadata_candidates(tmp_path):
    staged = tmp_path / "staged"
    (staged / "events").mkdir(parents=True)
    name = "source.parquet"
    data = pa.table({
        "source_row": [0, 1, 2, 3],
        "user_id": [1, 1, 1, 1],
        "timestamp": [100, 100, 100, 101],
        "recording_msid": ["x", "x", "y", "x"],
        "recording_mbid": pa.nulls(4, type=pa.string()),
        "title": ["same title"] * 4,
    })
    pq.write_table(data, staged / "events" / name)
    counts = reconciled_counts(4, 4, {})
    write_json(staged / "manifest.json", {"files": {name: counts}, "totals": counts})
    output = tmp_path / "duplicates"
    manifest = deduplicate(staged, output, batch_size=1)
    assert manifest["totals"] == reconciled_counts(4, 3, {"exact_duplicate": 1})
    kept = iter_retained(staged, output, name, ("source_row",), 2)
    assert [index for batch in kept for index in batch.column(0).to_pylist()] == [0, 2, 3]
