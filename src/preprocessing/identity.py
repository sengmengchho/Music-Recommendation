"""Separate direct observations from training-scoped recording aliases (P03.4)."""

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.config import load_data_config
from src.data.load import SourceFile, iter_batches
from src.preprocessing.clean import sha256
from src.preprocessing.contract import (
    EVENT_SCHEMA, VERSION, atomic_run, load_preprocessing_config, private_directory, write_json,
)
from src.preprocessing.deduplicate import iter_retained


SOURCE_FIELDS = (
    "source_file", "source_row", "user_id", "timestamp",
    "recording_msid", "recording_mbid", "submission_client", "music_service",
)
IDENTITY_SCHEMA = pa.schema(
    [EVENT_SCHEMA.field(name) for name in SOURCE_FIELDS[:-2]]
    + [
        pa.field("direct_recording_key", pa.large_string(), nullable=False),
        pa.field("client_group", pa.string(), nullable=False),
        pa.field("service_group", pa.string(), nullable=False),
    ],
    metadata=EVENT_SCHEMA.metadata,
)


def direct_keys(msid, mbid):
    empty = pa.scalar("", pa.large_string())
    observed_mbid = pc.binary_join_element_wise(pa.scalar("mbid:", pa.large_string()), mbid, empty)
    observed_msid = pc.binary_join_element_wise(pa.scalar("msid:", pa.large_string()), msid, empty)
    return pc.coalesce(observed_mbid, observed_msid)


def _source_group(values):
    # Fixed broad categories keep arbitrary source labels out of published evidence.
    labels = pc.utf8_lower(pc.utf8_trim_whitespace(values))
    return pc.if_else(
        pc.fill_null(pc.equal(labels, ""), True), "missing",
        pc.if_else(
            pc.match_substring_regex(labels, r"last[.]?fm"), "Last.fm",
            pc.if_else(
                pc.match_substring_regex(labels, r"spotify.*extended"), "Spotify Extended",
                pc.if_else(pc.match_substring(labels, "spotify"), "Spotify", "other"),
            ),
        ),
    )


@dataclass(frozen=True)
class TrainingAliases:
    train_end: int
    unambiguous: dict[str, str]
    ambiguous_count: int


def fit_aliases(batches: Iterable[pa.RecordBatch], train_end: int) -> TrainingAliases:
    """Only paired identifiers strictly before the split boundary can contribute."""
    unique = {}
    ambiguous = set()
    for batch in batches:
        msid = batch.column("recording_msid")
        mbid = batch.column("recording_mbid")
        valid = pc.and_(
            pc.less(batch.column("timestamp"), train_end),
            pc.and_(pc.is_valid(msid), pc.is_valid(mbid)),
        )
        for source, target in zip(
            pc.filter(msid, valid).to_pylist(), pc.filter(mbid, valid).to_pylist(), strict=True,
        ):
            if source in ambiguous:
                continue
            if source in unique and unique[source] != f"mbid:{target}":
                del unique[source]
                ambiguous.add(source)
            else:
                unique[source] = f"mbid:{target}"
    return TrainingAliases(train_end, unique, len(ambiguous))


def resolved_keys(batch: pa.RecordBatch, aliases: TrainingAliases) -> list[str]:
    """Return keys for coverage analysis, preserving direct keys on every training row."""
    direct = batch.column("direct_recording_key").to_pylist()
    return [
        aliases.unambiguous.get(msid, key) if timestamp >= aliases.train_end and mbid is None else key
        for timestamp, msid, mbid, key in zip(
            batch.column("timestamp").to_numpy(),
            batch.column("recording_msid").to_pylist(),
            batch.column("recording_mbid").to_pylist(),
            direct,
            strict=True,
        )
    ]


def index_identity(staged: Path, duplicates: Path, output: Path, batch_size: int) -> dict:
    manifest = duplicates / "manifest.json"
    expected = json.loads(manifest.read_text(encoding="utf-8"))
    if expected["staged_manifest_sha256"] != sha256(staged / "manifest.json"):
        raise ValueError("Duplicate ledger does not match the staged rows")
    result = {"version": VERSION, "duplicates_manifest_sha256": sha256(manifest), "files": {}}
    with atomic_run(output) as staging:
        for name, counts in expected["files"].items():
            rows = valid_mbid = 0
            previous_row = -1
            with pq.ParquetWriter(staging / name, IDENTITY_SCHEMA, compression="zstd") as writer:
                for batch in iter_retained(staged, duplicates, name, SOURCE_FIELDS, batch_size):
                    mbid = batch.column("recording_mbid")
                    direct = direct_keys(batch.column("recording_msid"), mbid)
                    lineage = batch.column("source_row").to_numpy()
                    if (direct.null_count or lineage[0] <= previous_row
                            or np.any(lineage[1:] <= lineage[:-1]) or lineage[-1] >= counts["input"]):
                        raise ValueError(f"Invalid direct identity or source lineage: {name}")
                    previous_row = int(lineage[-1])
                    index = pa.RecordBatch.from_arrays(
                        [batch.column(field) for field in SOURCE_FIELDS[:-2]]
                        + [direct, _source_group(batch.column("submission_client")),
                           _source_group(batch.column("music_service"))],
                        schema=IDENTITY_SCHEMA,
                    )
                    writer.write_batch(index)
                    rows += index.num_rows
                    valid_mbid += len(mbid) - mbid.null_count
            if rows != counts["retained"]:
                raise ValueError(f"Identity row count does not reconcile: {name}")
            result["files"][name] = {"rows": rows, "observed_mbid": valid_mbid, "fallback_msid": rows - valid_mbid}
        write_json(staging / "manifest.json", result)
    return result


def iter_identity(index: Path, names: Iterable[str], columns: tuple[str, ...],
                  batch_size: int) -> Iterator[pa.RecordBatch]:
    for name in names:
        yield from iter_batches(SourceFile(name, index / name), columns, batch_size=batch_size)


if __name__ == "__main__":
    cfg = load_data_config()
    root = private_directory(load_preprocessing_config())
    result = index_identity(
        root / "staged-v1", root / "duplicates-v1", root / "identity-v1", cfg["processing"]["batch_size"],
    )
    print(json.dumps({
        key: sum(entry[key] for entry in result["files"].values())
        for key in ("rows", "observed_mbid", "fallback_msid")
    }, sort_keys=True))
