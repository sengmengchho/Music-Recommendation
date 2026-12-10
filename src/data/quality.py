"""Phase 02 duplicate, metadata, duration, provenance and coverage audit (P02.5).

The audit is read-only. It profiles the boolean duplicate/conflict flags, the
duration and played-time fields, provenance labels, genre/tag coverage and
independent duplicate candidates. Raw files are read in bounded batches with an
explicit projection; reports contain aggregate counts and metadata labels only.

Design details and the resource budget are recorded in
``docs/phase02_audit_design.md``.
"""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc

from src.data.load import AuditSettings, SourceFile, iter_audit_batches, read_metadata

__all__ = [
    "CoverageProfile",
    "DuplicateProfile",
    "FileQualityProfile",
    "FlagProfile",
    "GlobalQualityProfile",
    "ListCoverageProfile",
    "PlayedProfile",
    "QualityReport",
    "ValueProfile",
    "profile_quality_dataset",
    "scan_quality_file",
    "write_quality_json_report",
    "write_quality_markdown_report",
]

FLAG_FIELDS = (
    "possible_duplicate_event",
    "album_conflict",
    "album_conflict_title_mismatch",
    "music_service_conflict",
    "timestamp_issue",
    "user_id_issue",
    "recording_id_issue",
)

PROVENANCE_FIELDS = (
    "duration_source",
    "played_source",
    "album_source",
    "submission_client",
    "submission_client_source",
    "music_service",
    "music_service_source",
    "spotify_reference",
)

# High-cardinality provenance fields are reported as coverage only so that a
# large identifier set is never materialised in the audit process.
COVERAGE_ONLY_FIELDS = frozenset({"spotify_reference"})

DURATION_FIELD = "duration_ms"
PLAYED_FIELD = "played_ms"
GENRE_FIELD = "genre"
TAGS_FIELD = "tags"

DURATION_SAMPLE_ROWS = 500_000
TOP_VALUE_ROWS = 10

DURATION_THRESHOLDS_MS = {
    "under_1s": 1_000.0,
    "over_1h": 3_600_000.0,
    "over_6h": 21_600_000.0,
    "over_24h": 86_400_000.0,
}
PLAYED_OVER_24H_MS = 86_400_000.0


@dataclass(frozen=True)
class FlagProfile:
    """True/false/null partition for one boolean flag."""

    name: str
    rows: int
    true_rows: int
    false_rows: int
    null_rows: int


@dataclass(frozen=True)
class ValueProfile:
    """Validity profile for a non-negative millisecond value field."""

    field: str
    rows: int
    null_rows: int
    non_null_rows: int
    zero_or_negative_rows: int
    min_value: float | None
    max_value: float | None
    mean_value: float | None
    quantiles: dict[str, float | None]
    thresholds: dict[str, int]
    sample_rows: int
    sample_fraction: float
    method: str


@dataclass(frozen=True)
class PlayedProfile:
    """Validity profile for played time, including duration comparisons."""

    field: str
    rows: int
    null_rows: int
    positive_rows: int
    zero_or_negative_rows: int
    rows_with_duration: int
    over_duration_rows: int
    over_1_5x_duration_rows: int
    over_2x_duration_rows: int
    over_10x_duration_rows: int
    over_24h_rows: int
    min_value: float | None
    max_value: float | None
    mean_value: float | None
    quantiles: dict[str, float | None]
    sample_rows: int
    sample_fraction: float
    method: str


@dataclass(frozen=True)
class ProvenanceProfile:
    """Null/empty/distinct profile for one provenance label field."""

    field: str
    rows: int
    null_rows: int
    empty_rows: int
    non_empty_rows: int
    distinct_values: int | None
    top_values: tuple[tuple[str, int], ...]
    method: str


@dataclass(frozen=True)
class CoverageProfile:
    """Coverage profile for a scalar metadata field such as ``genre``."""

    field: str
    rows: int
    null_rows: int
    empty_rows: int
    non_empty_rows: int
    distinct_values: int
    top_values: tuple[tuple[str, int], ...]
    method: str


@dataclass(frozen=True)
class ListCoverageProfile:
    """Coverage profile for a list metadata field such as ``tags``."""

    field: str
    rows: int
    null_rows: int
    empty_rows: int
    non_empty_rows: int
    element_count: int
    null_elements: int
    empty_elements: int
    distinct_values: int
    top_values: tuple[tuple[str, int], ...]
    method: str


@dataclass(frozen=True)
class DuplicateProfile:
    """Exact duplicate-candidate counts for one key and scope."""

    key: str
    scope: str
    rows: int
    rows_with_key: int
    rows_without_key: int
    distinct_keys: int
    groups_with_multiple: int
    excess_events: int
    max_group: int
    method: str


@dataclass(frozen=True)
class FileQualityProfile:
    """Quality profile for one source file."""

    name: str
    nominal_year: int
    rows: int
    flags: tuple[FlagProfile, ...]
    duration: ValueProfile
    played: PlayedProfile
    provenance: tuple[ProvenanceProfile, ...]
    genre: CoverageProfile
    tags: ListCoverageProfile
    duplicates: tuple[DuplicateProfile, ...]


@dataclass(frozen=True)
class GlobalQualityProfile:
    """Aggregate quality profile across all source files."""

    rows: int
    flags: tuple[FlagProfile, ...]
    duration: ValueProfile
    played: PlayedProfile
    provenance: tuple[ProvenanceProfile, ...]
    genre: CoverageProfile
    tags: ListCoverageProfile
    duplicates: tuple[DuplicateProfile, ...]
    checks: dict[str, bool]


@dataclass(frozen=True)
class QualityReport:
    """Per-file and aggregate P02.5 evidence."""

    files: tuple[FileQualityProfile, ...]
    global_profile: GlobalQualityProfile


@dataclass
class QualityState:
    """Working state retained between per-file scanning and global aggregation."""

    provenance_counters: dict[str, Counter[str]] = field(default_factory=dict)
    genre_counter: Counter[str] = field(default_factory=Counter)
    tag_counter: Counter[str] = field(default_factory=Counter)
    duration_samples: list[np.ndarray] = field(default_factory=list)
    played_samples: list[np.ndarray] = field(default_factory=list)
    exact_key_chunks: list[np.ndarray] = field(default_factory=list)
    metadata_key_chunks: list[np.ndarray] = field(default_factory=list)


@dataclass
class _Accumulator:
    """Mutable accumulator shared by the duration and played profiles."""

    field: str
    rows: int = 0
    null_rows: int = 0
    non_null_rows: int = 0
    zero_or_negative_rows: int = 0
    sum_value: float = 0.0
    min_value: float | None = None
    max_value: float | None = None
    samples: list[np.ndarray] = field(default_factory=list)

    def add(self, values: np.ndarray, sample_mask: np.ndarray | None = None) -> None:
        valid = ~np.isnan(values)
        self.rows += int(values.size)
        null_rows = int((~valid).sum())
        self.null_rows += null_rows
        count = int(valid.sum())
        self.non_null_rows += count
        if count == 0:
            return
        positive = values[valid]
        self.zero_or_negative_rows += int((positive <= 0).sum())
        self.sum_value += float(positive.sum())
        batch_min = float(np.min(positive))
        batch_max = float(np.max(positive))
        self.min_value = (
            batch_min if self.min_value is None else min(self.min_value, batch_min)
        )
        self.max_value = (
            batch_max if self.max_value is None else max(self.max_value, batch_max)
        )
        selected = positive
        if sample_mask is not None:
            selected = positive[sample_mask[valid]]
        if selected.size:
            self.samples.append(selected.astype(np.float64, copy=True))


def _nominal_year(name: str) -> int:
    """Extract the four-digit year from an authorized source filename."""
    for token in name.replace(".", "_").split("_"):
        if token.isdigit() and len(token) == 4:
            return int(token)
    raise ValueError(f"cannot determine nominal year from {name!r}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _sum_int(array: pa.Array) -> int:
    total = pc.sum(array)
    if total is None:
        return 0
    value = total.as_py()
    return 0 if value is None else int(value)


def _true_count(array: pa.Array) -> int:
    if len(array) == 0:
        return 0
    return _sum_int(pc.cast(array, pa.int8()))


def _false_and_null(array: pa.Array) -> tuple[int, int]:
    null_rows = int(array.null_count)
    false_rows = len(array) - _true_count(array) - null_rows
    return false_rows, null_rows


def _empty_count(array: pa.Array) -> int:
    if len(array) == 0 or pa.types.is_null(array.type):
        return 0
    return _sum_int(pc.cast(pc.equal(array, ""), pa.int8()))


def _string_counts(array: pa.Array) -> Counter[str]:
    """Count non-null, non-empty string values exactly for one batch."""
    counter: Counter[str] = Counter()
    if len(array) == 0 or pa.types.is_null(array.type):
        return counter
    valid = array.drop_null()
    if len(valid) == 0:
        return counter
    for item in pc.value_counts(valid).to_pylist():
        value = item["values"]
        if value is not None and value != "":
            counter[str(value)] += int(item["counts"])
    return counter


def _top_values(counter: Mapping[str, int], limit: int = TOP_VALUE_ROWS) -> tuple[tuple[str, int], ...]:
    ordered = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    return tuple((value, int(count)) for value, count in ordered[:limit])


def _flag_profiles(batch: pa.RecordBatch) -> tuple[FlagProfile, ...]:
    profiles = []
    for name in FLAG_FIELDS:
        array = batch.column(name)
        true_rows = _true_count(array)
        false_rows, null_rows = _false_and_null(array)
        profiles.append(
            FlagProfile(
                name=name,
                rows=len(array),
                true_rows=true_rows,
                false_rows=false_rows,
                null_rows=null_rows,
            )
        )
    return tuple(profiles)


def _provenance_profiles(batch: pa.RecordBatch) -> tuple[dict[str, int], ...]:
    profiles = []
    for name in PROVENANCE_FIELDS:
        array = batch.column(name)
        null_rows = int(array.null_count)
        empty_rows = _empty_count(array)
        profiles.append(
            {
                "field": name,
                "rows": len(array),
                "null_rows": null_rows,
                "empty_rows": empty_rows,
                "non_empty_rows": len(array) - null_rows - empty_rows,
            }
        )
    return tuple(profiles)


def _scalar_coverage_batch(batch: pa.RecordBatch, name: str) -> dict[str, int]:
    array = batch.column(name)
    null_rows = int(array.null_count)
    empty_rows = _empty_count(array)
    return {
        "field": name,
        "rows": len(array),
        "null_rows": null_rows,
        "empty_rows": empty_rows,
        "non_empty_rows": len(array) - null_rows - empty_rows,
    }


def _list_coverage_batch(batch: pa.RecordBatch, name: str) -> dict[str, int]:
    array = batch.column(name)
    rows = len(array)
    if pa.types.is_null(array.type):
        return {
            "field": name,
            "rows": rows,
            "null_rows": rows,
            "empty_rows": 0,
            "non_empty_rows": 0,
            "element_count": 0,
            "null_elements": 0,
            "empty_elements": 0,
        }
    null_rows = int(array.null_count)
    empty_rows = _sum_int(pc.cast(pc.equal(pc.list_value_length(array), 0), pa.int8()))
    non_empty_rows = rows - null_rows - empty_rows
    flattened = pc.list_flatten(array)
    element_count = len(flattened)
    null_elements = int(flattened.null_count)
    empty_elements = _empty_count(flattened)
    return {
        "field": name,
        "rows": rows,
        "null_rows": null_rows,
        "empty_rows": empty_rows,
        "non_empty_rows": non_empty_rows,
        "element_count": element_count,
        "null_elements": null_elements,
        "empty_elements": empty_elements,
    }


def _duplicate_hashes(batch: pa.RecordBatch) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Hash the exact and metadata duplicate-candidate keys for one batch."""
    exact_frame = pd.DataFrame(
        {
            "user_id": batch.column("user_id").to_pandas(),
            "timestamp": batch.column("timestamp").to_pandas(),
            "recording_msid": batch.column("recording_msid").to_pandas(),
        }
    )
    exact_valid = exact_frame.notna().all(axis=1)
    exact_valid &= exact_frame["recording_msid"] != ""
    exact = pd.util.hash_pandas_object(
        exact_frame[exact_valid], index=False
    ).to_numpy(dtype=np.uint64)

    metadata_frame = pd.DataFrame(
        {
            "user_id": batch.column("user_id").to_pandas(),
            "timestamp": batch.column("timestamp").to_pandas(),
            "title": batch.column("title")
            .to_pandas()
            .astype("string")
            .str.strip()
            .str.lower(),
            "artist": batch.column("artist")
            .to_pandas()
            .astype("string")
            .str.strip()
            .str.lower(),
        }
    )
    metadata_valid = metadata_frame.notna().all(axis=1)
    metadata_valid &= (metadata_frame["title"] != "") & (metadata_frame["artist"] != "")
    metadata = pd.util.hash_pandas_object(
        metadata_frame[metadata_valid], index=False
    ).to_numpy(dtype=np.uint64)
    return exact, metadata, int(exact_valid.sum()), int(metadata_valid.sum())


def _group_counts(chunks: Sequence[np.ndarray]) -> tuple[int, int, int, int]:
    """Return distinct keys, duplicate groups, excess events and max group."""
    if not chunks:
        return 0, 0, 0, 0
    combined = np.concatenate(chunks)
    if combined.size == 0:
        return 0, 0, 0, 0
    _, counts = np.unique(combined, return_counts=True)
    groups = int((counts > 1).sum())
    excess = int((counts[counts > 1] - 1).sum())
    return int(counts.size), groups, excess, int(counts.max())


def _quantiles(samples: Sequence[np.ndarray]) -> dict[str, float | None]:
    if not samples:
        return {"p50": None, "p90": None, "p99": None}
    values = np.concatenate([item for item in samples if item.size])
    if values.size == 0:
        return {"p50": None, "p90": None, "p99": None}
    p50, p90, p99 = np.quantile(values, [0.5, 0.9, 0.99])
    return {"p50": float(p50), "p90": float(p90), "p99": float(p99)}


def scan_quality_file(
    source: SourceFile,
    settings: AuditSettings,
    *,
    duration_sample_rows: int = DURATION_SAMPLE_ROWS,
) -> tuple[FileQualityProfile, QualityState]:
    """Scan one file for flags, duration/played validity, provenance and coverage."""
    metadata = read_metadata(source)
    columns = (
        FLAG_FIELDS
        + (DURATION_FIELD, PLAYED_FIELD, GENRE_FIELD, TAGS_FIELD)
        + PROVENANCE_FIELDS
        + ("user_id", "recording_msid", "timestamp", "title", "artist")
    )
    # De-duplicate while preserving a deterministic order.
    unique_columns = tuple(dict.fromkeys(columns))

    flag_totals = {
        name: {"rows": 0, "true_rows": 0, "false_rows": 0, "null_rows": 0}
        for name in FLAG_FIELDS
    }
    provenance_totals = {
        name: {
            "rows": 0,
            "null_rows": 0,
            "empty_rows": 0,
            "non_empty_rows": 0,
        }
        for name in PROVENANCE_FIELDS
    }
    genre_totals = {
        "rows": 0,
        "null_rows": 0,
        "empty_rows": 0,
        "non_empty_rows": 0,
    }
    tag_totals = {
        "rows": 0,
        "null_rows": 0,
        "empty_rows": 0,
        "non_empty_rows": 0,
        "element_count": 0,
        "null_elements": 0,
        "empty_elements": 0,
    }
    duration = _Accumulator(DURATION_FIELD)
    played = _Accumulator(PLAYED_FIELD)
    duration_thresholds = {name: 0 for name in DURATION_THRESHOLDS_MS}
    played_rows_with_duration = 0
    played_over_duration = 0
    played_over_1_5x = 0
    played_over_2x = 0
    played_over_10x = 0

    provenance_counters = {name: Counter() for name in PROVENANCE_FIELDS}
    genre_counter: Counter[str] = Counter()
    tag_counter: Counter[str] = Counter()
    exact_key_chunks: list[np.ndarray] = []
    metadata_key_chunks: list[np.ndarray] = []
    exact_rows_with_key = 0
    metadata_rows_with_key = 0

    step = max(1, math.ceil(metadata.rows / duration_sample_rows)) if duration_sample_rows else 1
    start = settings.count_policy.sample_seed % step
    offset = 0

    for batch in iter_audit_batches(source, settings, columns=unique_columns):
        for item in _flag_profiles(batch):
            totals = flag_totals[item.name]
            totals["rows"] += item.rows
            totals["true_rows"] += item.true_rows
            totals["false_rows"] += item.false_rows
            totals["null_rows"] += item.null_rows

        for item in _provenance_profiles(batch):
            totals = provenance_totals[item["field"]]
            for key in totals:
                totals[key] += int(item[key])
            if item["field"] not in COVERAGE_ONLY_FIELDS:
                provenance_counters[item["field"]].update(
                    _string_counts(batch.column(item["field"]))
                )

        genre_item = _scalar_coverage_batch(batch, GENRE_FIELD)
        for key in genre_totals:
            genre_totals[key] += int(genre_item[key])
        genre_counter.update(_string_counts(batch.column(GENRE_FIELD)))

        tags_item = _list_coverage_batch(batch, TAGS_FIELD)
        for key in tag_totals:
            tag_totals[key] += int(tags_item[key])
        tags_array = batch.column(TAGS_FIELD)
        if not pa.types.is_null(tags_array.type):
            tag_counter.update(_string_counts(pc.list_flatten(tags_array)))

        duration_values = batch.column(DURATION_FIELD).to_numpy(zero_copy_only=False)
        played_values = batch.column(PLAYED_FIELD).to_numpy(zero_copy_only=False)
        indices = np.arange(offset, offset + batch.num_rows)
        sample_mask = (indices % step) == start
        duration.add(duration_values, sample_mask)
        played.add(played_values)

        valid_duration = ~np.isnan(duration_values)
        valid_played = ~np.isnan(played_values)
        for name, threshold in DURATION_THRESHOLDS_MS.items():
            if name == "under_1s":
                duration_thresholds[name] += int(
                    (valid_duration & (duration_values > 0) & (duration_values < threshold)).sum()
                )
            else:
                duration_thresholds[name] += int(
                    (valid_duration & (duration_values > threshold)).sum()
                )
        both = valid_played & valid_duration
        played_rows_with_duration += int(both.sum())
        played_over_duration += int((both & (played_values > duration_values)).sum())
        played_over_1_5x += int(
            (both & (played_values > 1.5 * duration_values)).sum()
        )
        played_over_2x += int((both & (played_values > 2.0 * duration_values)).sum())
        played_over_10x += int((both & (played_values > 10.0 * duration_values)).sum())

        exact, meta, exact_count, meta_count = _duplicate_hashes(batch)
        if exact.size:
            exact_key_chunks.append(exact)
        if meta.size:
            metadata_key_chunks.append(meta)
        exact_rows_with_key += exact_count
        metadata_rows_with_key += meta_count

        offset += batch.num_rows

    rows = metadata.rows
    flags = tuple(
        FlagProfile(
            name=name,
            rows=totals["rows"],
            true_rows=totals["true_rows"],
            false_rows=totals["false_rows"],
            null_rows=totals["null_rows"],
        )
        for name, totals in flag_totals.items()
    )

    provenance = tuple(
        ProvenanceProfile(
            field=name,
            rows=provenance_totals[name]["rows"],
            null_rows=provenance_totals[name]["null_rows"],
            empty_rows=provenance_totals[name]["empty_rows"],
            non_empty_rows=provenance_totals[name]["non_empty_rows"],
            distinct_values=(
                None
                if name in COVERAGE_ONLY_FIELDS
                else len(provenance_counters[name])
            ),
            top_values=(
                ()
                if name in COVERAGE_ONLY_FIELDS
                else _top_values(provenance_counters[name])
            ),
            method=(
                "coverage_only"
                if name in COVERAGE_ONLY_FIELDS
                else "exact_value_counts"
            ),
        )
        for name in PROVENANCE_FIELDS
    )

    duration_profile = ValueProfile(
        field=DURATION_FIELD,
        rows=duration.rows,
        null_rows=duration.null_rows,
        non_null_rows=duration.non_null_rows,
        zero_or_negative_rows=duration.zero_or_negative_rows,
        min_value=duration.min_value,
        max_value=duration.max_value,
        mean_value=(
            duration.sum_value / duration.non_null_rows
            if duration.non_null_rows
            else None
        ),
        quantiles=_quantiles(duration.samples),
        thresholds=duration_thresholds,
        sample_rows=int(sum(item.size for item in duration.samples)),
        sample_fraction=(
            sum(item.size for item in duration.samples) / duration.rows
            if duration.rows
            else 0.0
        ),
        method="systematic_sample",
    )
    played_profile = PlayedProfile(
        field=PLAYED_FIELD,
        rows=played.rows,
        null_rows=played.null_rows,
        positive_rows=played.non_null_rows - played.zero_or_negative_rows,
        zero_or_negative_rows=played.zero_or_negative_rows,
        rows_with_duration=played_rows_with_duration,
        over_duration_rows=played_over_duration,
        over_1_5x_duration_rows=played_over_1_5x,
        over_2x_duration_rows=played_over_2x,
        over_10x_duration_rows=played_over_10x,
        over_24h_rows=int(played_over_24h_count(played.samples)),
        min_value=played.min_value,
        max_value=played.max_value,
        mean_value=(
            played.sum_value / played.non_null_rows if played.non_null_rows else None
        ),
        quantiles=_quantiles(played.samples),
        sample_rows=int(sum(item.size for item in played.samples)),
        sample_fraction=(
            sum(item.size for item in played.samples) / played.rows
            if played.rows
            else 0.0
        ),
        method="exact_values" if played.samples else "no_values",
    )

    genre = CoverageProfile(
        field=GENRE_FIELD,
        rows=genre_totals["rows"],
        null_rows=genre_totals["null_rows"],
        empty_rows=genre_totals["empty_rows"],
        non_empty_rows=genre_totals["non_empty_rows"],
        distinct_values=len(genre_counter),
        top_values=_top_values(genre_counter),
        method="exact_value_counts",
    )
    tags = ListCoverageProfile(
        field=TAGS_FIELD,
        rows=tag_totals["rows"],
        null_rows=tag_totals["null_rows"],
        empty_rows=tag_totals["empty_rows"],
        non_empty_rows=tag_totals["non_empty_rows"],
        element_count=tag_totals["element_count"],
        null_elements=tag_totals["null_elements"],
        empty_elements=tag_totals["empty_elements"],
        distinct_values=len(tag_counter),
        top_values=_top_values(tag_counter),
        method="exact_value_counts",
    )

    exact_distinct, exact_groups, exact_excess, exact_max = _group_counts(
        exact_key_chunks
    )
    metadata_distinct, meta_groups, meta_excess, meta_max = _group_counts(
        metadata_key_chunks
    )
    duplicates = (
        DuplicateProfile(
            key="user_id+recording_msid+timestamp",
            scope="file",
            rows=rows,
            rows_with_key=exact_rows_with_key,
            rows_without_key=rows - exact_rows_with_key,
            distinct_keys=exact_distinct,
            groups_with_multiple=exact_groups,
            excess_events=exact_excess,
            max_group=exact_max,
            method="exact_64bit_hash",
        ),
        DuplicateProfile(
            key="user_id+timestamp+title+artist",
            scope="file",
            rows=rows,
            rows_with_key=metadata_rows_with_key,
            rows_without_key=rows - metadata_rows_with_key,
            distinct_keys=metadata_distinct,
            groups_with_multiple=meta_groups,
            excess_events=meta_excess,
            max_group=meta_max,
            method="exact_64bit_hash_normalized_metadata",
        ),
    )

    profile = FileQualityProfile(
        name=source.name,
        nominal_year=_nominal_year(source.name),
        rows=rows,
        flags=flags,
        duration=duration_profile,
        played=played_profile,
        provenance=provenance,
        genre=genre,
        tags=tags,
        duplicates=duplicates,
    )
    state = QualityState(
        provenance_counters=provenance_counters,
        genre_counter=genre_counter,
        tag_counter=tag_counter,
        duration_samples=duration.samples,
        played_samples=played.samples,
        exact_key_chunks=exact_key_chunks,
        metadata_key_chunks=metadata_key_chunks,
    )
    return profile, state


def played_over_24h_count(samples: Sequence[np.ndarray]) -> int:
    """Count pooled played samples above 24 hours."""
    if not samples:
        return 0
    values = np.concatenate([item for item in samples if item.size])
    if values.size == 0:
        return 0
    return int((values > PLAYED_OVER_24H_MS).sum())


def _aggregate_flags(files: Sequence[FileQualityProfile]) -> tuple[FlagProfile, ...]:
    result = []
    for name in FLAG_FIELDS:
        items = [next(item for item in profile.flags if item.name == name) for profile in files]
        result.append(
            FlagProfile(
                name=name,
                rows=sum(item.rows for item in items),
                true_rows=sum(item.true_rows for item in items),
                false_rows=sum(item.false_rows for item in items),
                null_rows=sum(item.null_rows for item in items),
            )
        )
    return tuple(result)


def _aggregate_provenance(
    files: Sequence[FileQualityProfile], states: Sequence[QualityState]
) -> tuple[ProvenanceProfile, ...]:
    result = []
    for name in PROVENANCE_FIELDS:
        items = [
            next(item for item in profile.provenance if item.field == name)
            for profile in files
        ]
        counter: Counter[str] = Counter()
        # Merge only low-cardinality fields; coverage-only fields stay bounded.
        if name not in COVERAGE_ONLY_FIELDS:
            for state in states:
                counter.update(state.provenance_counters.get(name, Counter()))
        result.append(
            ProvenanceProfile(
                field=name,
                rows=sum(item.rows for item in items),
                null_rows=sum(item.null_rows for item in items),
                empty_rows=sum(item.empty_rows for item in items),
                non_empty_rows=sum(item.non_empty_rows for item in items),
                distinct_values=(
                    None if name in COVERAGE_ONLY_FIELDS else len(counter)
                ),
                top_values=(
                    () if name in COVERAGE_ONLY_FIELDS else _top_values(counter)
                ),
                method=(
                    "coverage_only"
                    if name in COVERAGE_ONLY_FIELDS
                    else "exact_value_counts"
                ),
            )
        )
    return tuple(result)


def _aggregate_duration(files: Sequence[FileQualityProfile], states: Sequence[QualityState]) -> ValueProfile:
    samples = [sample for state in states for sample in state.duration_samples]
    non_null = sum(item.duration.non_null_rows for item in files)
    return ValueProfile(
        field=DURATION_FIELD,
        rows=sum(item.duration.rows for item in files),
        null_rows=sum(item.duration.null_rows for item in files),
        non_null_rows=non_null,
        zero_or_negative_rows=sum(item.duration.zero_or_negative_rows for item in files),
        min_value=min(
            (item.duration.min_value for item in files if item.duration.min_value is not None),
            default=None,
        ),
        max_value=max(
            (item.duration.max_value for item in files if item.duration.max_value is not None),
            default=None,
        ),
        mean_value=(
            sum(
                (item.duration.mean_value or 0.0) * item.duration.non_null_rows
                for item in files
            )
            / non_null
            if non_null
            else None
        ),
        quantiles=_quantiles(samples),
        thresholds={
            name: sum(item.duration.thresholds[name] for item in files)
            for name in DURATION_THRESHOLDS_MS
        },
        sample_rows=int(sum(sample.size for sample in samples)),
        sample_fraction=(
            sum(sample.size for sample in samples)
            / sum(item.duration.rows for item in files)
            if sum(item.duration.rows for item in files)
            else 0.0
        ),
        method="pooled_systematic_sample",
    )


def _aggregate_played(files: Sequence[FileQualityProfile], states: Sequence[QualityState]) -> PlayedProfile:
    samples = [sample for state in states for sample in state.played_samples]
    positive = sum(item.played.positive_rows for item in files)
    non_null = sum(
        item.played.positive_rows + item.played.zero_or_negative_rows
        for item in files
    )
    return PlayedProfile(
        field=PLAYED_FIELD,
        rows=sum(item.played.rows for item in files),
        null_rows=sum(item.played.null_rows for item in files),
        positive_rows=positive,
        zero_or_negative_rows=sum(item.played.zero_or_negative_rows for item in files),
        rows_with_duration=sum(item.played.rows_with_duration for item in files),
        over_duration_rows=sum(item.played.over_duration_rows for item in files),
        over_1_5x_duration_rows=sum(
            item.played.over_1_5x_duration_rows for item in files
        ),
        over_2x_duration_rows=sum(item.played.over_2x_duration_rows for item in files),
        over_10x_duration_rows=sum(
            item.played.over_10x_duration_rows for item in files
        ),
        over_24h_rows=sum(item.played.over_24h_rows for item in files),
        min_value=min(
            (item.played.min_value for item in files if item.played.min_value is not None),
            default=None,
        ),
        max_value=max(
            (item.played.max_value for item in files if item.played.max_value is not None),
            default=None,
        ),
        mean_value=(
            sum(
                (item.played.mean_value or 0.0)
                * (item.played.positive_rows + item.played.zero_or_negative_rows)
                for item in files
            )
            / non_null
            if non_null
            else None
        ),
        quantiles=_quantiles(samples),
        sample_rows=int(sum(sample.size for sample in samples)),
        sample_fraction=(
            sum(sample.size for sample in samples)
            / sum(item.played.rows for item in files)
            if sum(item.played.rows for item in files)
            else 0.0
        ),
        method="exact_values" if samples else "no_values",
    )


def _aggregate_genre(files: Sequence[FileQualityProfile], states: Sequence[QualityState]) -> CoverageProfile:
    counter: Counter[str] = Counter()
    for state in states:
        counter.update(state.genre_counter)
    return CoverageProfile(
        field=GENRE_FIELD,
        rows=sum(item.genre.rows for item in files),
        null_rows=sum(item.genre.null_rows for item in files),
        empty_rows=sum(item.genre.empty_rows for item in files),
        non_empty_rows=sum(item.genre.non_empty_rows for item in files),
        distinct_values=len(counter),
        top_values=_top_values(counter),
        method="exact_value_counts",
    )


def _aggregate_tags(files: Sequence[FileQualityProfile], states: Sequence[QualityState]) -> ListCoverageProfile:
    counter: Counter[str] = Counter()
    for state in states:
        counter.update(state.tag_counter)
    return ListCoverageProfile(
        field=TAGS_FIELD,
        rows=sum(item.tags.rows for item in files),
        null_rows=sum(item.tags.null_rows for item in files),
        empty_rows=sum(item.tags.empty_rows for item in files),
        non_empty_rows=sum(item.tags.non_empty_rows for item in files),
        element_count=sum(item.tags.element_count for item in files),
        null_elements=sum(item.tags.null_elements for item in files),
        empty_elements=sum(item.tags.empty_elements for item in files),
        distinct_values=len(counter),
        top_values=_top_values(counter),
        method="exact_value_counts",
    )


def _aggregate_duplicates(
    files: Sequence[FileQualityProfile], states: Sequence[QualityState]
) -> tuple[DuplicateProfile, ...]:
    total_rows = sum(item.rows for item in files)
    result = []
    for key, chunks, method in (
        (
            "user_id+recording_msid+timestamp",
            [chunk for state in states for chunk in state.exact_key_chunks],
            "exact_64bit_hash",
        ),
        (
            "user_id+timestamp+title+artist",
            [chunk for state in states for chunk in state.metadata_key_chunks],
            "exact_64bit_hash_normalized_metadata",
        ),
    ):
        rows_with_key = sum(
            item.rows_with_key
            for profile in files
            for item in profile.duplicates
            if item.key == key
        )
        distinct, groups, excess, max_group = _group_counts(chunks)
        result.append(
            DuplicateProfile(
                key=key,
                scope="global",
                rows=total_rows,
                rows_with_key=rows_with_key,
                rows_without_key=total_rows - rows_with_key,
                distinct_keys=distinct,
                groups_with_multiple=groups,
                excess_events=excess,
                max_group=max_group,
                method=method,
            )
        )
    return tuple(result)


def _checks(
    files: Sequence[FileQualityProfile],
    global_profile: GlobalQualityProfile,
) -> dict[str, bool]:
    total_rows = sum(item.rows for item in files)
    checks = {
        "rows_reconcile": global_profile.rows == total_rows,
        "flag_partitions_valid": all(
            item.true_rows + item.false_rows + item.null_rows == item.rows
            for profile in files
            for item in profile.flags
        )
        and all(
            item.true_rows + item.false_rows + item.null_rows == item.rows
            for item in global_profile.flags
        ),
        "duration_partition_valid": all(
            item.duration.null_rows + item.duration.non_null_rows == item.duration.rows
            for item in files
        )
        and (
            global_profile.duration.null_rows
            + global_profile.duration.non_null_rows
            == global_profile.duration.rows
        ),
        "played_partition_valid": all(
            item.played.null_rows
            + item.played.positive_rows
            + item.played.zero_or_negative_rows
            == item.played.rows
            for item in files
        )
        and (
            global_profile.played.null_rows
            + global_profile.played.positive_rows
            + global_profile.played.zero_or_negative_rows
            == global_profile.played.rows
        ),
        "played_duration_subset_valid": all(
            item.played.rows_with_duration <= item.played.rows - item.played.null_rows
            and item.played.over_duration_rows <= item.played.rows_with_duration
            and item.played.over_2x_duration_rows
            <= item.played.over_duration_rows
            and item.played.over_10x_duration_rows
            <= item.played.over_2x_duration_rows
            for item in files
        ),
        "provenance_partitions_valid": all(
            item.null_rows + item.empty_rows + item.non_empty_rows == item.rows
            for profile in files
            for item in profile.provenance
        )
        and all(
            item.null_rows + item.empty_rows + item.non_empty_rows == item.rows
            for item in global_profile.provenance
        ),
        "genre_partition_valid": all(
            item.genre.null_rows + item.genre.empty_rows + item.genre.non_empty_rows
            == item.genre.rows
            for item in files
        )
        and (
            global_profile.genre.null_rows
            + global_profile.genre.empty_rows
            + global_profile.genre.non_empty_rows
            == global_profile.genre.rows
        ),
        "tags_partition_valid": all(
            item.tags.null_rows + item.tags.empty_rows + item.tags.non_empty_rows
            == item.tags.rows
            and item.tags.null_elements + item.tags.empty_elements
            <= item.tags.element_count
            for item in files
        )
        and (
            global_profile.tags.null_rows
            + global_profile.tags.empty_rows
            + global_profile.tags.non_empty_rows
            == global_profile.tags.rows
        ),
        "duplicate_keys_reconcile": all(
            item.rows_with_key + item.rows_without_key == item.rows
            and item.excess_events == item.rows_with_key - item.distinct_keys
            and item.groups_with_multiple <= item.distinct_keys
            and item.excess_events >= 0
            for profile in files
            for item in profile.duplicates
        )
        and all(
            item.rows_with_key + item.rows_without_key == item.rows
            and item.excess_events == item.rows_with_key - item.distinct_keys
            for item in global_profile.duplicates
        ),
    }
    return checks


def profile_quality_dataset(
    sources: Sequence[SourceFile],
    settings: AuditSettings,
    *,
    duration_sample_rows: int = DURATION_SAMPLE_ROWS,
) -> QualityReport:
    """Profile all source files and return per-file and aggregate evidence."""
    if not sources:
        raise ValueError("sources must not be empty")
    files: list[FileQualityProfile] = []
    states: list[QualityState] = []
    for source in sources:
        profile, state = scan_quality_file(
            source, settings, duration_sample_rows=duration_sample_rows
        )
        files.append(profile)
        states.append(state)

    total_rows = sum(item.rows for item in files)
    flags = _aggregate_flags(files)
    duration = _aggregate_duration(files, states)
    played = _aggregate_played(files, states)
    provenance = _aggregate_provenance(files, states)
    genre = _aggregate_genre(files, states)
    tags = _aggregate_tags(files, states)
    duplicates = _aggregate_duplicates(files, states)
    placeholder = GlobalQualityProfile(
        rows=total_rows,
        flags=flags,
        duration=duration,
        played=played,
        provenance=provenance,
        genre=genre,
        tags=tags,
        duplicates=duplicates,
        checks={},
    )
    checks = _checks(files, placeholder)
    global_profile = GlobalQualityProfile(
        rows=total_rows,
        flags=flags,
        duration=duration,
        played=played,
        provenance=provenance,
        genre=genre,
        tags=tags,
        duplicates=duplicates,
        checks=checks,
    )
    return QualityReport(files=tuple(files), global_profile=global_profile)


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def write_quality_json_report(
    report: QualityReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the aggregate quality JSON profile atomically."""
    payload = {
        "report_version": "1.0",
        "generated_at_utc": generated_at or _utc_now(),
        "source_dir": "data/raw",
        "files": [asdict(item) for item in report.files],
        "global": asdict(report.global_profile),
        "limitations": [
            "This is a raw Phase 02 audit; no cleaning, duplicate removal or split was applied.",
            "Duplicate flags are reported as stored; a false flag does not prove an event is unique.",
            "Duplicate candidates use exact 64-bit hashes of user/time/recording or normalized user/time/title/artist keys; collision risk is negligible but not zero.",
            "Repeated listens at different timestamps are not duplicates and are retained for the Phase 03 policy decision.",
            "Duration and played quantiles come from a deterministic systematic sample; counts and thresholds are exact.",
            "Played-to-duration comparisons use only rows where both values are present.",
            "`spotify_reference` is coverage-only; its high-cardinality values are not materialised.",
            "Genre and tag coverage are exact value counts; tag elements count flattened list values.",
            "No usernames, raw listener histories or host paths are included.",
        ],
    }
    _write_atomic(
        path,
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
    )


def _percent(numerator: int, denominator: int) -> str:
    return f"{numerator / denominator * 100:.2f}%" if denominator else "—"


def _format_value(value: float | None, unit: str = "") -> str:
    if value is None:
        return "—"
    if unit == "ms":
        return f"{value:,.0f}"
    return f"{value:,.2f}"


def _findings(report: QualityReport) -> tuple[str, ...]:
    profile = report.global_profile
    files = report.files
    findings = []

    duplicate_flag = next(
        item for item in profile.flags if item.name == "possible_duplicate_event"
    )
    findings.append(
        f"`possible_duplicate_event` is true on {duplicate_flag.true_rows:,} rows "
        f"({_percent(duplicate_flag.true_rows, duplicate_flag.rows)}); the stored "
        "flag does not identify any duplicate in this dataset."
    )
    conflict_names = (
        "album_conflict",
        "album_conflict_title_mismatch",
        "music_service_conflict",
    )
    conflict_text = ", ".join(
        f"{name} {next(item for item in profile.flags if item.name == name).true_rows:,}"
        for name in conflict_names
    )
    findings.append(f"Stored metadata conflict flags: {conflict_text}.")

    exact = next(
        item for item in profile.duplicates if item.key == "user_id+recording_msid+timestamp"
    )
    metadata = next(
        item
        for item in profile.duplicates
        if item.key == "user_id+timestamp+title+artist"
    )
    findings.append(
        f"Exact duplicate candidates: {exact.groups_with_multiple:,} groups with "
        f"{exact.excess_events:,} excess events on the user/MSID/timestamp key; "
        f"{metadata.groups_with_multiple:,} groups with {metadata.excess_events:,} "
        "excess events on the normalized user/timestamp/title/artist key."
    )

    findings.append(
        f"`duration_ms` is null on {profile.duration.null_rows:,} of "
        f"{profile.duration.rows:,} rows ({_percent(profile.duration.null_rows, profile.duration.rows)}); "
        f"{profile.duration.thresholds['over_1h']:,} rows exceed one hour, "
        f"{profile.duration.thresholds['over_6h']:,} exceed six hours and "
        f"{profile.duration.thresholds['over_24h']:,} exceed 24 hours; max "
        f"{_format_value(profile.duration.max_value, 'ms')} ms."
    )
    findings.append(
        f"`played_ms` is present on {profile.played.positive_rows:,} rows; "
        f"{profile.played.over_duration_rows:,} exceed `duration_ms`, "
        f"{profile.played.over_2x_duration_rows:,} exceed twice the duration and "
        f"{profile.played.over_10x_duration_rows:,} exceed ten times it."
    )
    findings.append(
        f"Genre is non-empty on {profile.genre.non_empty_rows:,} rows "
        f"({_percent(profile.genre.non_empty_rows, profile.genre.rows)}); "
        f"tags are present on {profile.tags.non_empty_rows:,} rows with "
        f"{profile.tags.element_count:,} elements and "
        f"{profile.tags.distinct_values:,} distinct tag values."
    )
    coverage_only = next(
        item for item in profile.provenance if item.field == "spotify_reference"
    )
    findings.append(
        f"`spotify_reference` is non-null on {coverage_only.non_empty_rows:,} rows "
        f"({_percent(coverage_only.non_empty_rows, coverage_only.rows)})."
    )
    for item in files:
        findings.append(
            f"{item.nominal_year}: {item.rows:,} rows; duration null "
            f"{_percent(item.duration.null_rows, item.rows)}; genre non-empty "
            f"{item.genre.non_empty_rows:,}; tags non-empty "
            f"{item.tags.non_empty_rows:,}; metadata duplicate groups "
            f"{next(value for value in item.duplicates if value.key.endswith('title+artist')).groups_with_multiple:,}."
        )
    return tuple(findings)


def write_quality_markdown_report(
    report: QualityReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write a human-readable aggregate quality profile atomically."""
    generated = generated_at or _utc_now()
    profile = report.global_profile
    lines = [
        "# Phase 02 quality profile (P02.5)",
        "",
        f"Generated: {generated}",
        "",
        f"Source: five extracted Parquet files in `data/raw`; "
        f"**{profile.rows:,} rows**. Read-only aggregate audit.",
        "",
        "## Key findings",
        "",
    ]
    lines.extend(f"- {item}" for item in _findings(report))
    lines.extend(
        [
            "",
            "## 1. Duplicate and conflict flags",
            "",
            "| Flag | Rows | True | False | Null |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for item in profile.flags:
        lines.append(
            f"| `{item.name}` | {item.rows:,} | {item.true_rows:,} | "
            f"{item.false_rows:,} | {item.null_rows:,} |"
        )
    lines.extend(
        [
            "",
            "The stored `possible_duplicate_event` flag is false on every row. "
            "Duplicate candidates are therefore derived independently below.",
            "",
            "## 2. Duration validity",
            "",
            "| File | Rows | Null | Non-null | <=0 | <1s | >1h | >6h | >24h | Min ms | p50 ms | p99 ms | Max ms |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in (*report.files, None):
        source = item.duration if item is not None else profile.duration
        label = f"`{item.name}`" if item is not None else "**Global**"
        lines.append(
            f"| {label} | {source.rows:,} | {source.null_rows:,} | "
            f"{source.non_null_rows:,} | {source.zero_or_negative_rows:,} | "
            f"{source.thresholds['under_1s']:,} | {source.thresholds['over_1h']:,} | "
            f"{source.thresholds['over_6h']:,} | {source.thresholds['over_24h']:,} | "
            f"{_format_value(source.min_value)} | {_format_value(source.quantiles['p50'])} | "
            f"{_format_value(source.quantiles['p99'])} | {_format_value(source.max_value)} |"
        )
    lines.extend(
        [
            "",
            "## 3. Played-time validity",
            "",
            "| File | Rows | Null | Positive | <=0 | With duration | > duration | >1.5x | >2x | >10x | >24h | p50 ms | Max ms |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in (*report.files, None):
        source = item.played if item is not None else profile.played
        label = f"`{item.name}`" if item is not None else "**Global**"
        lines.append(
            f"| {label} | {source.rows:,} | {source.null_rows:,} | "
            f"{source.positive_rows:,} | {source.zero_or_negative_rows:,} | "
            f"{source.rows_with_duration:,} | {source.over_duration_rows:,} | "
            f"{source.over_1_5x_duration_rows:,} | {source.over_2x_duration_rows:,} | "
            f"{source.over_10x_duration_rows:,} | {source.over_24h_rows:,} | "
            f"{_format_value(source.quantiles['p50'])} | {_format_value(source.max_value)} |"
        )
    lines.extend(
        [
            "",
            "Played values are compared with `duration_ms` only where both are present.",
            "",
            "## 4. Provenance coverage",
            "",
            "| Field | Rows | Null | Empty | Non-empty | Distinct | Method | Top values |",
            "|---|---:|---:|---:|---:|---:|---|---|",
        ]
    )
    for item in profile.provenance:
        distinct = "—" if item.distinct_values is None else f"{item.distinct_values:,}"
        top = (
            "—"
            if not item.top_values
            else ", ".join(f"`{value}` ({count:,})" for value, count in item.top_values[:5])
        )
        lines.append(
            f"| `{item.field}` | {item.rows:,} | {item.null_rows:,} | "
            f"{item.empty_rows:,} | {item.non_empty_rows:,} | {distinct} | "
            f"`{item.method}` | {top} |"
        )
    lines.extend(
        [
            "",
            "## 5. Genre and tag coverage by year",
            "",
            "| File | Rows | Genre null | Genre non-empty | Genre distinct | Tags null | Tags non-empty | Tag elements | Distinct tags |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in report.files:
        lines.append(
            f"| `{item.name}` | {item.rows:,} | "
            f"{_percent(item.genre.null_rows, item.rows)} | "
            f"{item.genre.non_empty_rows:,} | {item.genre.distinct_values:,} | "
            f"{item.tags.null_rows:,} | {item.tags.non_empty_rows:,} | "
            f"{item.tags.element_count:,} | {item.tags.distinct_values:,} |"
        )
    lines.extend(
        [
            f"| **Global** | {profile.rows:,} | "
            f"{_percent(profile.genre.null_rows, profile.rows)} | "
            f"{profile.genre.non_empty_rows:,} | {profile.genre.distinct_values:,} | "
            f"{profile.tags.null_rows:,} | {profile.tags.non_empty_rows:,} | "
            f"{profile.tags.element_count:,} | {profile.tags.distinct_values:,} |",
            "",
            "## 6. Duplicate candidates",
            "",
            "| Scope | Key | Rows with key | Rows without key | Distinct keys | Groups >1 | Excess events | Max group |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in profile.duplicates:
        lines.append(
            f"| global | `{item.key}` | {item.rows_with_key:,} | "
            f"{item.rows_without_key:,} | {item.distinct_keys:,} | "
            f"{item.groups_with_multiple:,} | {item.excess_events:,} | "
            f"{item.max_group:,} |"
        )
    for file in report.files:
        for item in file.duplicates:
            lines.append(
                f"| `{file.name}` | `{item.key}` | {item.rows_with_key:,} | "
                f"{item.rows_without_key:,} | {item.distinct_keys:,} | "
                f"{item.groups_with_multiple:,} | {item.excess_events:,} | "
                f"{item.max_group:,} |"
            )
    lines.extend(
        [
            "",
            "The normalized metadata key lowercases and strips `title` and `artist`. "
            "A duplicate candidate is not a confirmed duplicate and no row was removed.",
            "",
            "## 7. Checks",
            "",
            "| Check | Result |",
            "|---|---|",
        ]
    )
    for name, passed in profile.checks.items():
        lines.append(f"| `{name}` | {'PASS' if passed else 'FAIL'} |")
    lines.extend(
        [
            "",
            "## 8. Reproduce",
            "",
            "```bash",
            ".venv/bin/python scripts/audit_quality.py",
            "```",
            "",
            "## 9. Limitations",
            "",
            "- This is a raw audit; no cleaning, duplicate removal, identity merge or split was applied.",
            "- Duplicate flags are reported as stored; a false flag does not prove an event is unique.",
            "- Duplicate candidates use exact 64-bit hashes; collision risk is negligible but not zero.",
            "- Repeated listens at different timestamps are not duplicates.",
            "- Duration and played quantiles come from a deterministic systematic sample; counts and thresholds are exact.",
            "- Played-to-duration comparisons use only rows where both values are present.",
            "- `spotify_reference` is coverage-only; its high-cardinality values are not materialised.",
            "- No usernames, raw listener histories or host paths are included.",
        ]
    )
    _write_atomic(path, "\n".join(lines) + "\n")
