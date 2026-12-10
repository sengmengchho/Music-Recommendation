"""Targeted cleaning fixtures with synthetic values only."""

from datetime import datetime, timezone

import pyarrow as pa

from src.preprocessing.clean import clean_batch
from src.preprocessing.contract import EVENT_SCHEMA, SOURCE_COLUMNS


MSID = "128aaaab-1234-1234-1234-123456789abc"
MBID = "228aaaab-1234-1234-1234-123456789abc"
T = 1700000000
UTC = datetime.fromtimestamp(T, timezone.utc)


def make_batch(overrides):
    rows = [
        {"user_id": 1, "timestamp": T, "timestamp_utc": UTC, "recording_msid": MSID,
         "recording_mbid": None, **row}
        for row in overrides
    ]
    schema = pa.schema([EVENT_SCHEMA.field(name).with_nullable(True) for name in SOURCE_COLUMNS])
    return pa.RecordBatch.from_pylist(rows, schema=schema)


def test_timestamp_normalization_and_exclusion_precedence():
    batch = make_batch([
        {"timestamp": None}, {"timestamp_utc": None}, {"timestamp": T + 1, "user_id": 0},
        {"user_id": 0, "recording_msid": None}, {"recording_msid": "invalid"},
        {"recording_msid": None, "recording_mbid": MBID.upper()},
    ])
    kept, excluded, _ = clean_batch(batch, "example.parquet", 10)
    assert kept.column("source_row").to_pylist() == [10, 11, 15]
    assert kept.column("timestamp").to_pylist() == [T, T, T]
    assert kept.column("timestamp_utc").to_pylist() == [UTC, UTC, UTC]
    assert kept.column("recording_mbid").to_pylist() == [None, None, MBID]
    assert excluded.column("source_row").to_pylist() == [12, 13, 14]
    assert excluded.column("reason").to_pylist() == [
        "invalid_timestamp", "invalid_user", "invalid_recording",
    ]


def test_missing_tags_and_flags_preserve_distinctions():
    batch = make_batch([
        {"tags": None, "duration_ms": -5, "possible_duplicate_event": True},
        {"tags": [], "duration_ms": 100000000, "played_ms": 0.0},
        {"tags": ["example"], "duration_ms": float("inf"), "played_ms": -1.0},
    ])
    kept, excluded, defects = clean_batch(batch, "example.parquet", 0)
    assert excluded.num_rows == 0
    assert kept.column("tags").to_pylist() == [None, [], ["example"]]
    assert kept.column("possible_duplicate_event").to_pylist() == [True, None, None]
    assert kept.column("duration_ms").to_pylist() == [None, 100000000, None]
    assert kept.column("played_ms").to_pylist() == [None, 0, None]
    assert defects == {"duration_ms_invalid_to_null": 2, "played_ms_invalid_to_null": 1}
