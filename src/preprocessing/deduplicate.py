"""Confirm exact event duplicates without dropping metadata-only candidates (P03.3)."""

import json
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.config import load_data_config
from src.data.load import SourceFile, iter_batches
from src.preprocessing.clean import sha256
from src.preprocessing.contract import (
    EXCLUSION_SCHEMA, VERSION, ExclusionReason, atomic_run, load_preprocessing_config,
    private_directory, reconciled_counts, total_counts, write_json,
)


# Compare both direct IDs so disagreement or asymmetry is preserved for review.
EXACT_FIELDS = ("user_id", "timestamp", "recording_msid", "recording_mbid")


def event_hashes(batch: pa.RecordBatch) -> np.ndarray:
    return pd.util.hash_pandas_object(batch.select(EXACT_FIELDS).to_pandas(), index=False).to_numpy()


def confirm_duplicates(batches: Iterable[pa.RecordBatch], possible: np.ndarray, seen: set) -> list[int]:
    """Return discarded indices after checking equality of actual keys, in source order."""
    discarded = []
    for batch in batches:
        mask = np.isin(event_hashes(batch), possible)
        candidates = batch.filter(pa.array(mask))
        indices = candidates.column("source_row").to_pylist()
        fields = [candidates.column(name).to_pylist() for name in EXACT_FIELDS]
        for index, key in zip(indices, zip(*fields, strict=True), strict=True):
            if key in seen:
                discarded.append(index)
            else:
                seen.add(key)
    return discarded


def _event_batches(staged: Path, filename: str, columns: Sequence[str], batch_size: int):
    return iter_batches(SourceFile(filename, staged / "events" / filename), columns, batch_size=batch_size)


def deduplicate(staged: Path, output: Path, batch_size: int) -> dict:
    manifest_path = staged / "manifest.json"
    stage = json.loads(manifest_path.read_text(encoding="utf-8"))
    names = sorted(stage["files"])
    hashes = np.empty(stage["totals"]["retained"], dtype=np.uint64)
    offset = 0
    for name in names:
        for batch in _event_batches(staged, name, EXACT_FIELDS, batch_size):
            stop = offset + batch.num_rows
            hashes[offset:stop] = event_hashes(batch)
            offset = stop
    if offset != len(hashes):
        raise ValueError("Staged row count disagrees with its manifest")
    hashes.sort()
    possible = np.unique(hashes[1:][hashes[1:] == hashes[:-1]])
    del hashes

    result = {"version": VERSION, "staged_manifest_sha256": sha256(manifest_path),
              "files": {}, "exact_exclusions": 0}
    with atomic_run(output) as staging:
        (staging / "excluded").mkdir()
        seen = set()
        for name in names:
            rows = []
            if possible.size:
                # A shared seen set makes the survivor deterministic across file boundaries.
                tagged = _event_batches(staged, name, ("source_row", *EXACT_FIELDS), batch_size)
                rows = confirm_duplicates(tagged, possible, seen)
            ledger = pa.Table.from_arrays(
                [pa.repeat(pa.scalar(name), len(rows)), pa.array(rows, type=pa.int64()),
                 pa.repeat(pa.scalar(ExclusionReason.EXACT_DUPLICATE.value), len(rows))],
                schema=EXCLUSION_SCHEMA,
            )
            pq.write_table(ledger, staging / "excluded" / name, compression="zstd")
            counts = stage["files"][name]
            reasons = dict(counts["exclusions_by_reason"])
            if rows:
                reasons[ExclusionReason.EXACT_DUPLICATE.value] = len(rows)
            result["files"][name] = reconciled_counts(counts["input"], counts["retained"] - len(rows), reasons)
            result["exact_exclusions"] += len(rows)
        result["totals"] = total_counts(result["files"])
        write_json(staging / "manifest.json", result)
    return result


def iter_retained(staged: Path, duplicates: Path, filename: str,
                  columns: Sequence[str], batch_size: int) -> Iterator[pa.RecordBatch]:
    """Read the staged view with only confirmed exact duplicates removed."""
    removed = pq.read_table(duplicates / "excluded" / filename, columns=["source_row"])["source_row"]
    projection = tuple(dict.fromkeys((*columns, "source_row")))
    for batch in _event_batches(staged, filename, projection, batch_size):
        if len(removed):
            batch = batch.filter(pc.invert(pc.is_in(batch.column("source_row"), value_set=removed)))
        if batch.num_rows:
            yield batch.select(columns)


if __name__ == "__main__":
    config = load_data_config()
    root = private_directory(load_preprocessing_config())
    result = deduplicate(root / "staged-v1", root / "duplicates-v1", config["processing"]["batch_size"])
    print(json.dumps({"totals": result["totals"], "exact_exclusions": result["exact_exclusions"]}, sort_keys=True))
