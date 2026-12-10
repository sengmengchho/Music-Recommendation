"""Project, validate and stage the authorized source events (P03.2)."""

import hashlib
import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.config import load_data_config, resolve_path
from src.data.load import iter_batches, read_metadata, resolve_source_files
from src.preprocessing.contract import (
    CONFIG_PATH, EVENT_SCHEMA, EXCLUSION_SCHEMA, SOURCE_COLUMNS, VERSION,
    ExclusionReason, atomic_run, load_preprocessing_config, private_directory,
    reconciled_counts, total_counts, write_json,
)


UUID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
MAX_EPOCH_SECONDS = 253402300799


def _uuid(values):
    values = pc.utf8_lower(pc.utf8_trim_whitespace(values))
    return pc.if_else(pc.match_substring_regex(values, UUID_PATTERN), values, None)


def _timestamps(seconds, utc):
    millis = pc.cast(utc, pa.int64())
    at_second = pc.multiply(pc.divide(millis, 1000), 1000)
    usable_seconds = pc.and_(pc.greater(seconds, 0), pc.less_equal(seconds, MAX_EPOCH_SECONDS))
    usable_utc = pc.and_(
        pc.and_(pc.greater(millis, 0), pc.less_equal(millis, MAX_EPOCH_SECONDS * 1000)),
        pc.equal(at_second, millis),
    )
    seconds_millis = pc.multiply(pc.if_else(usable_seconds, seconds, None), 1000)
    agree = pc.equal(seconds_millis, millis)
    valid = pc.if_else(
        pc.is_null(seconds), usable_utc,
        pc.and_(usable_seconds, pc.if_else(pc.is_null(millis), True, agree)),
    )
    normal = pc.coalesce(seconds, pc.divide(millis, 1000))
    valid = pc.fill_null(valid, False)
    normal = pc.if_else(valid, normal, None)
    return normal, pc.cast(pc.multiply(normal, 1000), pa.timestamp("ms", "UTC")), valid


def clean_batch(batch: pa.RecordBatch, source: str, start_row: int):
    """Return retained rows, their disjoint exclusion ledger, and optional defect counts."""
    cols = {
        field.name: pc.cast(batch.column(field.name), field.type)
        for field in EVENT_SCHEMA if field.name in SOURCE_COLUMNS
    }
    cols["timestamp"], cols["timestamp_utc"], valid_time = _timestamps(cols["timestamp"], cols["timestamp_utc"])
    cols["recording_mbid"] = _uuid(cols["recording_mbid"])
    cols["recording_msid"] = _uuid(cols["recording_msid"])
    valid_user = pc.fill_null(pc.greater(cols["user_id"], 0), False)
    valid_recording = pc.or_(pc.is_valid(cols["recording_mbid"]), pc.is_valid(cols["recording_msid"]))
    reason = pc.if_else(
        pc.invert(valid_time), ExclusionReason.INVALID_TIMESTAMP.value,
        pc.if_else(
            pc.invert(valid_user), ExclusionReason.INVALID_USER.value,
            pc.if_else(pc.invert(valid_recording), ExclusionReason.INVALID_RECORDING.value, None),
        ),
    )
    optional_defects = {}
    for column, valid_range in (("duration_ms", pc.greater), ("played_ms", pc.greater_equal)):
        values = cols[column]
        valid = pc.and_(pc.is_finite(values), valid_range(values, 0.0))
        invalid = pc.and_(pc.is_valid(values), pc.invert(pc.fill_null(valid, False)))
        optional_defects[f"{column}_invalid_to_null"] = pc.sum(invalid).as_py() or 0
        cols[column] = pc.if_else(valid, values, None)
    cols["source_file"] = pa.repeat(pa.scalar(source), batch.num_rows)
    cols["source_row"] = pa.array(range(start_row, start_row + batch.num_rows), type=pa.int64())
    mask = pc.is_null(reason)
    retained = pa.RecordBatch.from_arrays(
        [pc.filter(cols[name], mask) for name in EVENT_SCHEMA.names], schema=EVENT_SCHEMA
    )
    rejected = pc.invert(mask)
    exclusions = pa.RecordBatch.from_arrays(
        [pc.filter(cols["source_file"], rejected), pc.filter(cols["source_row"], rejected),
         pc.filter(reason, rejected)], schema=EXCLUSION_SCHEMA
    )
    return retained, exclusions, optional_defects


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify_sources(config: Mapping) -> dict:
    expected = json.loads(resolve_path(config["paths"]["manifest"]).read_text(encoding="utf-8"))
    expected_by_name = {entry["name"]: entry for entry in expected["files"]}
    result = {}
    for source in resolve_source_files(config):
        entry = expected_by_name[source.name]
        metadata = read_metadata(source)
        schema = [
            {"name": field.name, "type": str(field.type), "nullable": field.nullable}
            for field in metadata.schema
        ]
        digest = sha256(source.path)
        if (digest != entry["sha256"] or source.path.stat().st_size != entry["size_bytes"]
                or metadata.rows != config["sources"]["expected_rows"][source.name]
                or metadata.rows != entry["num_rows"] or schema != entry["schema_arrow"]):
            raise ValueError(f"Source does not match the authorized manifest: {source.name}")
        result[source.name] = {"sha256": digest, "rows": metadata.rows}
    return result


def stage_sources(config: Mapping, output: Path) -> dict:
    sources = resolve_source_files(config)
    baseline = verify_sources(config)
    fingerprints = {source.name: source.path.stat() for source in sources}
    batch_size = config["processing"]["batch_size"]
    result = {"version": VERSION, "sources": baseline, "files": {}, "optional_defects": {},
              "preprocessing_config_sha256": sha256(CONFIG_PATH)}
    with atomic_run(output) as staging:
        (staging / "events").mkdir()
        (staging / "excluded").mkdir()
        for source in sources:
            input_rows = retained_count = 0
            rejected_counts = Counter()
            defects = Counter()
            with (
                pq.ParquetWriter(staging / "events" / source.name, EVENT_SCHEMA, compression="zstd") as events,
                pq.ParquetWriter(staging / "excluded" / source.name, EXCLUSION_SCHEMA, compression="zstd") as excluded,
            ):
                for batch in iter_batches(source, SOURCE_COLUMNS, batch_size=batch_size):
                    retained, rejected, batch_defects = clean_batch(batch, source.name, input_rows)
                    if retained.num_rows:
                        events.write_batch(retained)
                    if rejected.num_rows:
                        excluded.write_batch(rejected)
                        rejected_counts.update(rejected.column("reason").to_pylist())
                    input_rows += batch.num_rows
                    retained_count += retained.num_rows
                    defects.update(batch_defects)
            if input_rows != baseline[source.name]["rows"] or source.path.stat() != fingerprints[source.name]:
                # The scan itself can update atime, so only compare write-related stat fields.
                before, after = fingerprints[source.name], source.path.stat()
                if input_rows != baseline[source.name]["rows"] or (
                    before.st_size, before.st_mtime_ns, before.st_ino
                ) != (after.st_size, after.st_mtime_ns, after.st_ino):
                    raise ValueError(f"Source changed during processing: {source.name}")
            result["files"][source.name] = reconciled_counts(input_rows, retained_count, rejected_counts)
            result["optional_defects"][source.name] = dict(defects)
        result["totals"] = total_counts(result["files"])
        write_json(staging / "manifest.json", result)
    return result


if __name__ == "__main__":
    run = stage_sources(load_data_config(), private_directory(load_preprocessing_config()) / "staged-v1")
    print(json.dumps({"totals": run["totals"], "optional_defects": run["optional_defects"]}, sort_keys=True))
