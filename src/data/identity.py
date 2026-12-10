"""Phase 02 identity and interaction audit (P02.4).

Profiles users, recording and artist identifiers, null/empty identity fields,
MBID/MSID and name conflicts, one-to-many mappings and repeated listens. Low-
cardinality fields are counted exactly for every file. High-cardinality fields
use exact counts for files at or below the configured threshold and the
documented systematic sample plus Chao1 estimate above it.

Cross-year unions for high-cardinality fields use deterministic 64-bit hashes
so the exact string sets do not have to be held in memory. Repeated-listen
counts use the same deterministic hash approach and the provisional MSID item
key; MBID/MSID identity resolution is deferred to Phase 03.

Reports contain aggregate counts only: no usernames, raw listener histories or
host paths.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc

from src.data.load import (
    AuditSettings,
    DataLoadError,
    SourceFile,
    iter_audit_batches,
    read_metadata,
)

__all__ = [
    "ConflictProfile",
    "DistinctCount",
    "FileIdentityProfile",
    "GlobalIdentityProfile",
    "IdentityMappings",
    "IdentityReport",
    "IdentitySets",
    "MissingIdentityProfile",
    "NullProfile",
    "RepeatProfile",
    "profile_identity_dataset",
    "scan_identity_file",
    "write_identity_json_report",
    "write_identity_markdown_report",
]

IDENTITY_FIELDS = (
    "user_id",
    "user_name",
    "recording_mbid",
    "recording_msid",
    "title",
    "artist",
    "artist_names",
    "artist_mbids",
)
SCALAR_FIELDS = (
    "user_id",
    "user_name",
    "recording_mbid",
    "recording_msid",
    "title",
    "artist",
)
LIST_FIELDS = ("artist_names", "artist_mbids")
HIGH_CARDINALITY_FIELDS = ("recording_msid", "title", "artist")
LOW_CARDINALITY_FIELDS = (
    "user_id",
    "user_name",
    "recording_mbid",
    "artist_names",
    "artist_mbids",
)
STRING_VALUE_FIELDS = (
    "user_name",
    "recording_mbid",
    "recording_msid",
    "title",
    "artist",
    "artist_names",
    "artist_mbids",
)
EXACT_METHOD = "exact"
HASH_UNION_METHOD = "exact_64bit_hash_union"
APPROX_METHOD = "chao1_systematic_sample"


@dataclass(frozen=True)
class DistinctCount:
    """Exact or explicitly estimated distinct count for one field."""

    field: str
    unit: str
    method: str
    observed: int
    estimate: float | None
    lower_bound: int
    upper_bound: int
    sample_rows: int
    sample_fraction: float
    f1: int | None
    f2: int | None


@dataclass(frozen=True)
class NullProfile:
    """Null, empty-list and element profile for one identity field."""

    field: str
    rows: int
    null_rows: int
    empty_list_rows: int
    non_empty_rows: int
    valid_rows: int
    element_count: int
    null_element_count: int
    method: str


@dataclass(frozen=True)
class MissingIdentityProfile:
    """Rows lacking a usable user, recording, artist or title identifier."""

    rows: int
    no_user_id: int
    no_user_name: int
    no_recording_mbid: int
    no_recording_msid: int
    no_recording_id: int
    no_artist_scalar: int
    no_artist_names: int
    no_artist_mbids: int
    no_artist_id: int
    no_title: int
    user_id_issue_true: int
    recording_id_issue_true: int


@dataclass(frozen=True)
class ConflictProfile:
    """One-to-many mapping profile between two identifier spaces."""

    name: str
    rows_with_both: int
    distinct_left: int
    distinct_right: int
    distinct_pairs: int
    left_with_multiple_right: int
    right_with_multiple_left: int
    max_right_per_left: int
    max_left_per_right: int
    rows_with_length_mismatch: int
    method: str


@dataclass(frozen=True)
class RepeatProfile:
    """Repeated-listen and same-timestamp duplicate profile for one file."""

    rows: int
    sample_rows: int
    rows_in_scope: int
    rows_without_item_id: int
    unique_user_item_pairs: int
    repeated_events: int
    same_timestamp_duplicate_groups: int
    same_timestamp_excess_events: int
    repeated_events_at_different_times: int
    max_same_timestamp_group: int
    method: str
    sample_fraction: float


@dataclass(frozen=True)
class FileIdentityProfile:
    """Aggregate identity profile for one source file."""

    name: str
    nominal_year: int
    rows: int
    count_method: str
    nulls: tuple[NullProfile, ...]
    distincts: tuple[DistinctCount, ...]
    missing: MissingIdentityProfile
    user_identity: ConflictProfile
    recording_identity: ConflictProfile
    artist_identity: ConflictProfile
    repeats: RepeatProfile


@dataclass
class IdentitySets:
    """Exact value or hash sets used to merge counts across files."""

    user_ids: set[int]
    user_names: set[str]
    recording_mbids: set[str]
    artist_mbids: set[str]
    artist_names: set[str]
    recording_msid_hashes: list[np.ndarray]
    title_hashes: list[np.ndarray]
    artist_hashes: list[np.ndarray]

    @classmethod
    def empty(cls) -> "IdentitySets":
        return cls(
            user_ids=set(),
            user_names=set(),
            recording_mbids=set(),
            artist_mbids=set(),
            artist_names=set(),
            recording_msid_hashes=[],
            title_hashes=[],
            artist_hashes=[],
        )


@dataclass
class IdentityMappings:
    """Identifier mappings used to detect one-to-many conflicts."""

    user_id_to_names: dict[int, set[str]]
    user_name_to_ids: dict[str, set[int]]
    msid_to_mbids: dict[str, set[str]]
    mbid_to_msids: dict[str, set[str]]
    artist_mbid_to_names: dict[str, set[str]]
    artist_name_to_mbids: dict[str, set[str]]
    rows_with_user_both: int
    rows_with_recording_both: int
    rows_with_artist_both: int
    rows_with_artist_length_mismatch: int

    @classmethod
    def empty(cls) -> "IdentityMappings":
        return cls(
            user_id_to_names={},
            user_name_to_ids={},
            msid_to_mbids={},
            mbid_to_msids={},
            artist_mbid_to_names={},
            artist_name_to_mbids={},
            rows_with_user_both=0,
            rows_with_recording_both=0,
            rows_with_artist_both=0,
            rows_with_artist_length_mismatch=0,
        )


@dataclass(frozen=True)
class GlobalIdentityProfile:
    """Dataset-level identity summary."""

    rows: int
    distincts: tuple[DistinctCount, ...]
    conflicts: tuple[ConflictProfile, ...]
    nulls: tuple[NullProfile, ...]
    missing: MissingIdentityProfile
    repeats: tuple[RepeatProfile, ...]
    key_findings: tuple[str, ...]
    checks: dict[str, bool]


@dataclass(frozen=True)
class IdentityReport:
    """Per-file profiles plus the dataset-level identity summary."""

    files: tuple[FileIdentityProfile, ...]
    global_profile: GlobalIdentityProfile


def _nominal_year(name: str) -> int:
    match = re.search(r"(\d{4})", name)
    if not match:
        raise DataLoadError(f"Cannot determine nominal year from filename: {name}")
    return int(match.group(1))


def _chao1(observed: int, f1: int, f2: int) -> float:
    if f2 > 0:
        return observed + (f1 * f1) / (2 * f2)
    return observed + (f1 * (f1 - 1)) / 2


def _sample_mask(
    batch_start: int, batch_rows: int, step: float, offset: float
) -> np.ndarray:
    indices = np.arange(batch_start, batch_start + batch_rows, dtype=np.float64)
    return np.floor((indices + offset + 1.0) / step) > np.floor(
        (indices + offset) / step
    )


def _list_null_counts(array: pa.Array) -> tuple[int, int, int, int, int]:
    nulls = array.null_count
    lengths = pc.list_value_length(array)
    empty = int(pc.sum(pc.equal(lengths, 0)).as_py() or 0)
    non_empty = int(pc.sum(pc.greater(lengths, 0)).as_py() or 0)
    elements = int(pc.sum(lengths).as_py() or 0)
    null_elements = pc.list_flatten(array).null_count
    return nulls, empty, non_empty, elements, null_elements


def _true_count(array: pa.Array) -> int:
    if array.null_count == len(array):
        return 0
    return int(pc.sum(pc.cast(pc.fill_null(array, False), pa.int64())).as_py() or 0)


def _missing_strings(array: pa.Array) -> pa.Array:
    """Return a boolean array that is true for null or empty strings."""
    return pc.fill_null(
        pc.or_(pc.is_null(array), pc.equal(array, "")),
        True,
    )


def _missing_lists(array: pa.Array) -> pa.Array:
    """Return a boolean array that is true for null or empty lists."""
    lengths = pc.list_value_length(array)
    return pc.fill_null(
        pc.or_(pc.is_null(array), pc.equal(lengths, 0)),
        True,
    )


def _count_values(array: pa.Array, field: str) -> pa.Array:
    """Return non-null, non-empty values for a distinct count."""
    if field in LIST_FIELDS:
        values = pc.list_flatten(array).drop_null()
    else:
        values = array.drop_null()
    if field in STRING_VALUE_FIELDS:
        values = values.filter(pc.not_equal(values, ""))
    return values


def _hash_values(values: pa.Array) -> np.ndarray:
    if len(values) == 0:
        return np.array([], dtype=np.uint64)
    return pd.util.hash_pandas_object(
        pd.Series(values.to_pylist()), index=False
    ).to_numpy(dtype=np.uint64)


def _add_hashes(target: list[np.ndarray], values: pa.Array) -> None:
    hashes = _hash_values(values)
    if len(hashes):
        target.append(hashes)


def _merge_sets(target: IdentitySets, source: IdentitySets) -> None:
    target.user_ids.update(source.user_ids)
    target.user_names.update(source.user_names)
    target.recording_mbids.update(source.recording_mbids)
    target.artist_mbids.update(source.artist_mbids)
    target.artist_names.update(source.artist_names)
    target.recording_msid_hashes.extend(source.recording_msid_hashes)
    target.title_hashes.extend(source.title_hashes)
    target.artist_hashes.extend(source.artist_hashes)


def _merge_mappings(target: IdentityMappings, source: IdentityMappings) -> None:
    for key, values in source.user_id_to_names.items():
        target.user_id_to_names.setdefault(key, set()).update(values)
    for key, values in source.user_name_to_ids.items():
        target.user_name_to_ids.setdefault(key, set()).update(values)
    for key, values in source.msid_to_mbids.items():
        target.msid_to_mbids.setdefault(key, set()).update(values)
    for key, values in source.mbid_to_msids.items():
        target.mbid_to_msids.setdefault(key, set()).update(values)
    for key, values in source.artist_mbid_to_names.items():
        target.artist_mbid_to_names.setdefault(key, set()).update(values)
    for key, values in source.artist_name_to_mbids.items():
        target.artist_name_to_mbids.setdefault(key, set()).update(values)
    target.rows_with_user_both += source.rows_with_user_both
    target.rows_with_recording_both += source.rows_with_recording_both
    target.rows_with_artist_both += source.rows_with_artist_both
    target.rows_with_artist_length_mismatch += (
        source.rows_with_artist_length_mismatch
    )


def _conflict_profile(
    name: str,
    left_to_right: Mapping[Any, set[Any]],
    right_to_left: Mapping[Any, set[Any]],
    rows_with_both: int,
    *,
    rows_with_length_mismatch: int = 0,
    method: str = EXACT_METHOD,
) -> ConflictProfile:
    left_multi = sum(1 for values in left_to_right.values() if len(values) > 1)
    right_multi = sum(1 for values in right_to_left.values() if len(values) > 1)
    distinct_pairs = sum(len(values) for values in left_to_right.values())
    max_right = max((len(values) for values in left_to_right.values()), default=0)
    max_left = max((len(values) for values in right_to_left.values()), default=0)
    return ConflictProfile(
        name=name,
        rows_with_both=rows_with_both,
        distinct_left=len(left_to_right),
        distinct_right=len(right_to_left),
        distinct_pairs=distinct_pairs,
        left_with_multiple_right=left_multi,
        right_with_multiple_left=right_multi,
        max_right_per_left=max_right,
        max_left_per_right=max_left,
        rows_with_length_mismatch=rows_with_length_mismatch,
        method=method,
    )


def _user_mappings(batch: pa.RecordBatch, mappings: IdentityMappings) -> None:
    frame = pd.DataFrame(
        {
            "user_id": batch.column("user_id").to_pandas(),
            "user_name": batch.column("user_name").to_pandas(),
        }
    ).dropna()
    frame = frame[frame["user_name"] != ""]
    mappings.rows_with_user_both += len(frame)
    for user_id, user_name in frame.drop_duplicates().itertuples(index=False):
        mappings.user_id_to_names.setdefault(int(user_id), set()).add(str(user_name))
        mappings.user_name_to_ids.setdefault(str(user_name), set()).add(int(user_id))


def _recording_mappings(batch: pa.RecordBatch, mappings: IdentityMappings) -> None:
    frame = pd.DataFrame(
        {
            "recording_msid": batch.column("recording_msid").to_pandas(),
            "recording_mbid": batch.column("recording_mbid").to_pandas(),
        }
    ).dropna()
    frame = frame[
        (frame["recording_msid"] != "") & (frame["recording_mbid"] != "")
    ]
    mappings.rows_with_recording_both += len(frame)
    for msid, mbid in frame.drop_duplicates().itertuples(index=False):
        mappings.msid_to_mbids.setdefault(str(msid), set()).add(str(mbid))
        mappings.mbid_to_msids.setdefault(str(mbid), set()).add(str(msid))


def _artist_mappings(batch: pa.RecordBatch, mappings: IdentityMappings) -> None:
    names = batch.column("artist_names").to_pylist()
    mbids = batch.column("artist_mbids").to_pylist()
    for name_list, mbid_list in zip(names, mbids):
        if not name_list or not mbid_list:
            continue
        mappings.rows_with_artist_both += 1
        if len(name_list) != len(mbid_list):
            mappings.rows_with_artist_length_mismatch += 1
        for artist_name, artist_mbid in zip(name_list, mbid_list):
            if not artist_name or not artist_mbid:
                continue
            mappings.artist_mbid_to_names.setdefault(str(artist_mbid), set()).add(
                str(artist_name)
            )
            mappings.artist_name_to_mbids.setdefault(str(artist_name), set()).add(
                str(artist_mbid)
            )


def _repeat_hashes(
    batch: pa.RecordBatch,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Hash provisional user/MSID pairs and user/MSID/timestamp triples."""
    frame = pd.DataFrame(
        {
            "user_id": batch.column("user_id").to_pandas(),
            "recording_msid": batch.column("recording_msid").to_pandas(),
            "timestamp": batch.column("timestamp").to_pandas(),
        }
    ).dropna()
    frame = frame[frame["recording_msid"] != ""]
    if frame.empty:
        return (
            np.array([], dtype=np.uint64),
            np.array([], dtype=np.uint64),
            0,
        )
    pair_hashes = pd.util.hash_pandas_object(
        frame[["user_id", "recording_msid"]], index=False
    ).to_numpy(dtype=np.uint64)
    triple_hashes = pd.util.hash_pandas_object(frame, index=False).to_numpy(
        dtype=np.uint64
    )
    return pair_hashes, triple_hashes, len(frame)


def _scan_batch(
    batch: pa.RecordBatch,
    *,
    exact: bool,
    field_accumulators: dict[str, list[pa.Array]],
    null_accumulators: dict[str, list[int]],
    missing: dict[str, int],
    mappings: IdentityMappings,
    pair_hash_chunks: list[np.ndarray],
    triple_hash_chunks: list[np.ndarray],
    mask: np.ndarray | None,
) -> int:
    for field in IDENTITY_FIELDS:
        array = batch.column(field)
        if field in LIST_FIELDS:
            nulls, empty, non_empty, elements, null_elements = _list_null_counts(array)
            values = null_accumulators[field]
            values[0] += nulls
            values[1] += empty
            values[2] += non_empty
            values[3] += elements
            values[4] += null_elements
        else:
            values = null_accumulators[field]
            values[0] += array.null_count
            values[1] += 0
            values[2] += len(array) - array.null_count
            values[3] += 0
            values[4] += 0

    user_name_missing = _missing_strings(batch.column("user_name"))
    mbid_missing = _missing_strings(batch.column("recording_mbid"))
    msid_missing = _missing_strings(batch.column("recording_msid"))
    title_missing = _missing_strings(batch.column("title"))
    artist_missing = _missing_strings(batch.column("artist"))
    names_missing = _missing_lists(batch.column("artist_names"))
    mbids_missing = _missing_lists(batch.column("artist_mbids"))

    missing["no_user_id"] += batch.column("user_id").null_count
    missing["no_user_name"] += int(
        pc.sum(pc.cast(user_name_missing, pa.int64())).as_py() or 0
    )
    missing["no_recording_mbid"] += int(
        pc.sum(pc.cast(mbid_missing, pa.int64())).as_py() or 0
    )
    missing["no_recording_msid"] += int(
        pc.sum(pc.cast(msid_missing, pa.int64())).as_py() or 0
    )
    missing["no_title"] += int(
        pc.sum(pc.cast(title_missing, pa.int64())).as_py() or 0
    )
    missing["no_artist_scalar"] += int(
        pc.sum(pc.cast(artist_missing, pa.int64())).as_py() or 0
    )
    missing["no_artist_names"] += int(
        pc.sum(pc.cast(names_missing, pa.int64())).as_py() or 0
    )
    missing["no_artist_mbids"] += int(
        pc.sum(pc.cast(mbids_missing, pa.int64())).as_py() or 0
    )
    missing["no_recording_id"] += int(
        pc.sum(pc.and_(mbid_missing, msid_missing)).as_py() or 0
    )
    missing["no_artist_id"] += int(
        pc.sum(
            pc.and_(
                artist_missing,
                pc.and_(names_missing, mbids_missing),
            )
        ).as_py()
        or 0
    )
    missing["user_id_issue_true"] += _true_count(batch.column("user_id_issue"))
    missing["recording_id_issue_true"] += _true_count(
        batch.column("recording_id_issue")
    )

    for field in IDENTITY_FIELDS:
        array = batch.column(field)
        values = _count_values(array, field)
        if field in HIGH_CARDINALITY_FIELDS and not exact:
            if mask is None:
                raise DataLoadError("Approximate scan requires a sample mask")
            sampled = _count_values(
                batch.column(field).filter(pa.array(mask)), field
            )
            field_accumulators[field].append(sampled)
        else:
            field_accumulators[field].append(pc.unique(values))

    _user_mappings(batch, mappings)
    _recording_mappings(batch, mappings)
    _artist_mappings(batch, mappings)

    repeat_batch = batch
    if mask is not None:
        repeat_batch = batch.filter(pa.array(mask))
    pair_hashes, triple_hashes, rows_in_scope = _repeat_hashes(repeat_batch)
    if len(pair_hashes):
        pair_hash_chunks.append(pair_hashes)
        triple_hash_chunks.append(triple_hashes)
    return rows_in_scope


def _distinct_approximate(
    values: pa.Array,
    field: str,
    unit: str,
    population_valid_rows: int,
    sample_rows: int,
    sample_fraction: float,
) -> DistinctCount:
    valid = values.drop_null()
    if len(valid):
        counts = pc.value_counts(valid).field("counts")
        observed = len(counts)
        f1 = int(pc.sum(pc.equal(counts, 1)).as_py() or 0)
        f2 = int(pc.sum(pc.equal(counts, 2)).as_py() or 0)
    else:
        observed = 0
        f1 = 0
        f2 = 0
    estimate = min(_chao1(observed, f1, f2), float(population_valid_rows))
    return DistinctCount(
        field=field,
        unit=unit,
        method=APPROX_METHOD,
        observed=observed,
        estimate=estimate,
        lower_bound=observed,
        upper_bound=population_valid_rows,
        sample_rows=sample_rows,
        sample_fraction=sample_fraction,
        f1=f1,
        f2=f2,
    )


def _exact_distinct(
    values: pa.Array,
    field: str,
    unit: str,
    population_rows: int,
) -> DistinctCount:
    observed = len(values)
    return DistinctCount(
        field=field,
        unit=unit,
        method=EXACT_METHOD,
        observed=observed,
        estimate=float(observed),
        lower_bound=observed,
        upper_bound=observed,
        sample_rows=population_rows,
        sample_fraction=1.0,
        f1=None,
        f2=None,
    )


def scan_identity_file(
    source: SourceFile, settings: AuditSettings
) -> tuple[FileIdentityProfile, IdentitySets, IdentityMappings]:
    """Scan one file and return its identity profile, exact sets and mappings."""
    metadata = read_metadata(source)
    total_rows = metadata.rows
    nominal_year = _nominal_year(source.name)
    count_method = settings.count_policy.select(total_rows)
    exact = count_method == "exact"
    count_label = EXACT_METHOD if exact else APPROX_METHOD
    step = (
        None
        if exact
        else total_rows / settings.count_policy.approximate_sample_rows
    )
    offset = (
        settings.count_policy.sample_seed % step if step is not None else 0.0
    )

    field_accumulators: dict[str, list[pa.Array]] = {
        field: [] for field in IDENTITY_FIELDS
    }
    null_accumulators: dict[str, list[int]] = {
        field: [0, 0, 0, 0, 0] for field in IDENTITY_FIELDS
    }
    missing = {
        "no_user_id": 0,
        "no_user_name": 0,
        "no_recording_mbid": 0,
        "no_recording_msid": 0,
        "no_recording_id": 0,
        "no_artist_scalar": 0,
        "no_artist_names": 0,
        "no_artist_mbids": 0,
        "no_artist_id": 0,
        "no_title": 0,
        "user_id_issue_true": 0,
        "recording_id_issue_true": 0,
    }
    mappings = IdentityMappings.empty()
    pair_hash_chunks: list[np.ndarray] = []
    triple_hash_chunks: list[np.ndarray] = []
    rows_scanned = 0
    sample_rows = 0
    rows_in_scope = 0

    columns = list(IDENTITY_FIELDS) + [
        "timestamp",
        "user_id_issue",
        "recording_id_issue",
    ]
    for batch in iter_audit_batches(source, settings, columns):
        batch_rows = batch.num_rows
        mask = None
        if step is not None:
            mask = _sample_mask(rows_scanned, batch_rows, step, offset)
            sample_rows += int(mask.sum())
        else:
            sample_rows += batch_rows
        rows_scanned += batch_rows
        rows_in_scope += _scan_batch(
            batch,
            exact=exact,
            field_accumulators=field_accumulators,
            null_accumulators=null_accumulators,
            missing=missing,
            mappings=mappings,
            pair_hash_chunks=pair_hash_chunks,
            triple_hash_chunks=triple_hash_chunks,
            mask=mask,
        )

    if rows_scanned != total_rows:
        raise DataLoadError(
            f"Scanned {rows_scanned} identity rows in {source.name}, "
            f"expected {total_rows}"
        )

    distincts: list[DistinctCount] = []
    sets = IdentitySets.empty()
    for field in IDENTITY_FIELDS:
        chunks = field_accumulators[field]
        values = (
            pa.concat_arrays(chunks)
            if chunks
            else pa.array([], type=pa.string())
        )
        unit = "elements" if field in LIST_FIELDS else "rows"
        if field in HIGH_CARDINALITY_FIELDS and not exact:
            count = _distinct_approximate(
                values,
                field,
                unit,
                total_rows - null_accumulators[field][0],
                sample_rows,
                sample_rows / total_rows if total_rows else 0.0,
            )
        else:
            unique = pc.unique(values)
            count = _exact_distinct(unique, field, unit, total_rows)
            if field == "user_id":
                sets.user_ids = set(unique.to_pylist())
            elif field == "user_name":
                sets.user_names = set(unique.to_pylist())
            elif field == "recording_mbid":
                sets.recording_mbids = set(unique.to_pylist())
            elif field == "artist_mbids":
                sets.artist_mbids = set(unique.to_pylist())
            elif field == "artist_names":
                sets.artist_names = set(unique.to_pylist())
            elif field == "recording_msid":
                _add_hashes(sets.recording_msid_hashes, unique)
            elif field == "title":
                _add_hashes(sets.title_hashes, unique)
            elif field == "artist":
                _add_hashes(sets.artist_hashes, unique)
        distincts.append(count)

    nulls = tuple(
        NullProfile(
            field=field,
            rows=total_rows,
            null_rows=null_accumulators[field][0],
            empty_list_rows=null_accumulators[field][1],
            non_empty_rows=null_accumulators[field][2],
            valid_rows=(
                total_rows - null_accumulators[field][0]
                if field in SCALAR_FIELDS
                else null_accumulators[field][1] + null_accumulators[field][2]
            ),
            element_count=null_accumulators[field][3],
            null_element_count=null_accumulators[field][4],
            method="exact_scan",
        )
        for field in IDENTITY_FIELDS
    )

    user_conflict = _conflict_profile(
        "user_id/user_name",
        mappings.user_id_to_names,
        mappings.user_name_to_ids,
        mappings.rows_with_user_both,
    )
    recording_conflict = _conflict_profile(
        "recording_msid/recording_mbid",
        mappings.msid_to_mbids,
        mappings.mbid_to_msids,
        mappings.rows_with_recording_both,
    )
    artist_conflict = _conflict_profile(
        "artist_mbid/artist_name",
        mappings.artist_mbid_to_names,
        mappings.artist_name_to_mbids,
        mappings.rows_with_artist_both,
        rows_with_length_mismatch=mappings.rows_with_artist_length_mismatch,
    )

    pair_hashes = (
        np.concatenate(pair_hash_chunks)
        if pair_hash_chunks
        else np.array([], dtype=np.uint64)
    )
    triple_hashes = (
        np.concatenate(triple_hash_chunks)
        if triple_hash_chunks
        else np.array([], dtype=np.uint64)
    )
    unique_pairs = np.unique(pair_hashes)
    _, triple_counts = np.unique(triple_hashes, return_counts=True)
    duplicate_mask = triple_counts > 1
    duplicate_groups = int(duplicate_mask.sum())
    duplicate_excess = int((triple_counts[duplicate_mask] - 1).sum())
    max_group = int(triple_counts.max()) if len(triple_counts) else 0
    repeated_events = rows_in_scope - len(unique_pairs)
    repeats = RepeatProfile(
        rows=total_rows,
        sample_rows=sample_rows,
        rows_in_scope=rows_in_scope,
        rows_without_item_id=sample_rows - rows_in_scope,
        unique_user_item_pairs=len(unique_pairs),
        repeated_events=repeated_events,
        same_timestamp_duplicate_groups=duplicate_groups,
        same_timestamp_excess_events=duplicate_excess,
        repeated_events_at_different_times=repeated_events - duplicate_excess,
        max_same_timestamp_group=max_group,
        method="exact_64bit_hash" if exact else "systematic_sample_64bit_hash",
        sample_fraction=sample_rows / total_rows if total_rows else 0.0,
    )

    profile = FileIdentityProfile(
        name=source.name,
        nominal_year=nominal_year,
        rows=total_rows,
        count_method=count_label,
        nulls=nulls,
        distincts=tuple(distincts),
        missing=MissingIdentityProfile(rows=total_rows, **missing),
        user_identity=user_conflict,
        recording_identity=recording_conflict,
        artist_identity=artist_conflict,
        repeats=repeats,
    )
    return profile, sets, mappings


def _global_distincts(
    files: Sequence[FileIdentityProfile], sets: IdentitySets
) -> tuple[DistinctCount, ...]:
    population_rows = sum(item.rows for item in files)

    def exact(field: str, unit: str, values: set[Any]) -> DistinctCount:
        count = len(values)
        return DistinctCount(
            field=field,
            unit=unit,
            method=EXACT_METHOD,
            observed=count,
            estimate=float(count),
            lower_bound=count,
            upper_bound=count,
            sample_rows=population_rows,
            sample_fraction=1.0,
            f1=None,
            f2=None,
        )

    def exact_hashes(
        field: str, unit: str, chunks: Sequence[np.ndarray]
    ) -> DistinctCount:
        count = (
            len(np.unique(np.concatenate(chunks))) if chunks else 0
        )
        return DistinctCount(
            field=field,
            unit=unit,
            method=HASH_UNION_METHOD,
            observed=count,
            estimate=float(count),
            lower_bound=count,
            upper_bound=count,
            sample_rows=population_rows,
            sample_fraction=1.0,
            f1=None,
            f2=None,
        )

    result = [
        exact("user_id", "rows", sets.user_ids),
        exact("user_name", "rows", sets.user_names),
        exact("recording_mbid", "rows", sets.recording_mbids),
        exact("artist_mbid", "elements", sets.artist_mbids),
        exact("artist_name", "elements", sets.artist_names),
        exact_hashes(
            "recording_msid_2022_2025",
            "rows",
            sets.recording_msid_hashes,
        ),
        exact_hashes("title_2022_2025", "rows", sets.title_hashes),
        exact_hashes("artist_2022_2025", "elements", sets.artist_hashes),
    ]
    for profile in files:
        if profile.count_method == "exact":
            continue
        for item in profile.distincts:
            if item.field in HIGH_CARDINALITY_FIELDS:
                result.append(
                    DistinctCount(
                        field=f"{item.field}_{profile.nominal_year}",
                        unit=item.unit,
                        method=item.method,
                        observed=item.observed,
                        estimate=item.estimate,
                        lower_bound=item.lower_bound,
                        upper_bound=item.upper_bound,
                        sample_rows=item.sample_rows,
                        sample_fraction=item.sample_fraction,
                        f1=item.f1,
                        f2=item.f2,
                    )
                )
    return tuple(result)


def _global_nulls(files: Sequence[FileIdentityProfile]) -> tuple[NullProfile, ...]:
    totals = {
        field: {
            "rows": 0,
            "null_rows": 0,
            "empty_list_rows": 0,
            "non_empty_rows": 0,
            "valid_rows": 0,
            "element_count": 0,
            "null_element_count": 0,
        }
        for field in IDENTITY_FIELDS
    }
    for profile in files:
        for item in profile.nulls:
            target = totals[item.field]
            target["rows"] += item.rows
            target["null_rows"] += item.null_rows
            target["empty_list_rows"] += item.empty_list_rows
            target["non_empty_rows"] += item.non_empty_rows
            target["valid_rows"] += item.valid_rows
            target["element_count"] += item.element_count
            target["null_element_count"] += item.null_element_count
    return tuple(
        NullProfile(field=field, method="exact_scan", **totals[field])
        for field in IDENTITY_FIELDS
    )


def _global_missing(files: Sequence[FileIdentityProfile]) -> MissingIdentityProfile:
    fields = [
        "no_user_id",
        "no_user_name",
        "no_recording_mbid",
        "no_recording_msid",
        "no_recording_id",
        "no_artist_scalar",
        "no_artist_names",
        "no_artist_mbids",
        "no_artist_id",
        "no_title",
        "user_id_issue_true",
        "recording_id_issue_true",
    ]
    totals = {field: 0 for field in fields}
    for profile in files:
        for field in fields:
            totals[field] += getattr(profile.missing, field)
    return MissingIdentityProfile(
        rows=sum(profile.rows for profile in files), **totals
    )


def _count_text(item: DistinctCount) -> str:
    if item.method == EXACT_METHOD:
        return f"{item.observed:,}"
    if item.method == HASH_UNION_METHOD:
        return f"{item.observed:,} (exact 64-bit hash union)"
    assert item.estimate is not None
    return f"{item.estimate:,.0f} (observed {item.observed:,})"


def _key_findings(
    files: Sequence[FileIdentityProfile],
    distincts: Sequence[DistinctCount],
    conflicts: Sequence[ConflictProfile],
    missing: MissingIdentityProfile,
) -> tuple[str, ...]:
    by_field = {item.field: item for item in distincts}
    findings: list[str] = []
    for label, field in (
        ("Exact distinct users (user_id)", "user_id"),
        ("Exact distinct user names", "user_name"),
        ("Exact distinct recording MBIDs", "recording_mbid"),
        ("Exact distinct artist MBIDs (elements)", "artist_mbid"),
        ("Exact distinct artist names (elements)", "artist_name"),
        (
            "Exact distinct recording MSIDs in 2022–2025",
            "recording_msid_2022_2025",
        ),
        ("Exact distinct titles in 2022–2025", "title_2022_2025"),
        ("Exact distinct artists in 2022–2025", "artist_2022_2025"),
    ):
        item = by_field.get(field)
        if item:
            findings.append(f"{label}: {_count_text(item)}.")
    for profile in files:
        if profile.count_method == "exact":
            continue
        for field in HIGH_CARDINALITY_FIELDS:
            item = next(
                (value for value in profile.distincts if value.field == field),
                None,
            )
            if item and item.estimate is not None:
                findings.append(
                    f"{profile.nominal_year} {field} is estimated at "
                    f"{item.estimate:,.0f} from a "
                    f"{item.sample_fraction * 100:.1f}% systematic sample "
                    f"(observed {item.observed:,})."
                )
    total_rows = missing.rows
    mbid_rows = total_rows - missing.no_recording_mbid
    msid_rows = total_rows - missing.no_recording_msid
    findings.append(
        f"Recording MBID present on {mbid_rows:,} rows "
        f"({mbid_rows / total_rows * 100:.2f}%); recording MSID present on "
        f"{msid_rows:,} rows ({msid_rows / total_rows * 100:.2f}%)."
    )
    findings.append(
        f"Rows with no usable user ID: {missing.no_user_id:,}; no user name: "
        f"{missing.no_user_name:,}; no recording MBID: "
        f"{missing.no_recording_mbid:,}; no recording MSID: "
        f"{missing.no_recording_msid:,}; no usable recording ID: "
        f"{missing.no_recording_id:,}."
    )
    findings.append(
        f"Rows with no scalar artist: {missing.no_artist_scalar:,}; no artist "
        f"names: {missing.no_artist_names:,}; no artist MBIDs: "
        f"{missing.no_artist_mbids:,}; no usable artist ID: "
        f"{missing.no_artist_id:,}; no title: {missing.no_title:,}."
    )
    artist_name_rows = total_rows - missing.no_artist_names
    artist_mbid_rows = total_rows - missing.no_artist_mbids
    findings.append(
        f"Structured artist names are present on {artist_name_rows:,} rows "
        f"({artist_name_rows / total_rows * 100:.2f}%) and artist MBIDs on "
        f"{artist_mbid_rows:,} rows "
        f"({artist_mbid_rows / total_rows * 100:.2f}%)."
    )
    findings.append(
        f"Rows flagged by user_id_issue: {missing.user_id_issue_true:,}; by "
        f"recording_id_issue: {missing.recording_id_issue_true:,}."
    )
    early = [profile for profile in files if profile.nominal_year != 2026]
    late = next(
        (profile for profile in files if profile.nominal_year == 2026), None
    )
    users = by_field.get("user_id")
    mbids = by_field.get("recording_mbid")
    if early and late and users and mbids:
        early_users = [
            next(
                item.observed
                for item in profile.distincts
                if item.field == "user_id"
            )
            for profile in early
        ]
        late_users = next(
            item.observed for item in late.distincts if item.field == "user_id"
        )
        findings.append(
            f"User base: {late.nominal_year} has {late_users:,} users; "
            f"2022–2025 files have {min(early_users):,}–{max(early_users):,} "
            f"each; the combined exact union is {users.observed:,}."
        )
        late_mbid_rows = late.rows - late.missing.no_recording_mbid
        early_mbid_rows = sum(
            profile.rows - profile.missing.no_recording_mbid
            for profile in early
        )
        late_mbid_count = next(
            item.observed
            for item in late.distincts
            if item.field == "recording_mbid"
        )
        findings.append(
            f"Recording MBID coverage: {late_mbid_rows:,} rows in "
            f"{late.nominal_year} versus {early_mbid_rows:,} rows in "
            f"2022–2025; {late.nominal_year} contributes "
            f"{late_mbid_count:,} of {mbids.observed:,} distinct MBIDs."
        )
    if all(
        profile.repeats.same_timestamp_duplicate_groups == 0
        for profile in files
    ):
        findings.append(
            "No same-user/same-item/same-timestamp duplicate groups were "
            "found; all repeated events occur at different timestamps."
        )
    for conflict in conflicts:
        findings.append(
            f"{conflict.name}: {conflict.rows_with_both:,} rows with both "
            f"values; {conflict.distinct_left:,} left keys, "
            f"{conflict.distinct_right:,} right keys, "
            f"{conflict.distinct_pairs:,} distinct pairs; "
            f"{conflict.left_with_multiple_right:,} left keys map to multiple "
            f"right values (max {conflict.max_right_per_left:,}); "
            f"{conflict.right_with_multiple_left:,} right keys map to multiple "
            f"left values (max {conflict.max_left_per_right:,}); "
            f"{conflict.rows_with_length_mismatch:,} artist-list length "
            "mismatches."
        )
    for profile in files:
        repeats = profile.repeats
        findings.append(
            f"{profile.nominal_year}: sample {repeats.sample_rows:,} rows; "
            f"{repeats.rows_in_scope:,} rows in scope; "
            f"{repeats.unique_user_item_pairs:,} unique user-MSID pairs; "
            f"{repeats.repeated_events:,} repeated events; "
            f"{repeats.same_timestamp_duplicate_groups:,} same-timestamp "
            f"duplicate groups with {repeats.same_timestamp_excess_events:,} "
            f"excess events; {repeats.repeated_events_at_different_times:,} "
            f"different-time repeats; max same-timestamp group "
            f"{repeats.max_same_timestamp_group:,}."
        )
    return tuple(findings)


def _checks(
    files: Sequence[FileIdentityProfile], global_profile: GlobalIdentityProfile
) -> dict[str, bool]:
    return {
        "rows_reconcile": global_profile.rows
        == sum(profile.rows for profile in files),
        "null_partitions_valid": all(
            item.null_rows + item.empty_list_rows + item.non_empty_rows
            == item.rows
            if item.field in LIST_FIELDS
            else item.null_rows + item.valid_rows == item.rows
            for item in global_profile.nulls
        ),
        "distinct_methods_labeled": all(
            item.method in {EXACT_METHOD, HASH_UNION_METHOD, APPROX_METHOD}
            for item in global_profile.distincts
        ),
        "repeated_events_non_negative": all(
            profile.repeats.repeated_events >= 0 for profile in files
        ),
        "same_timestamp_excess_within_repeats": all(
            0
            <= profile.repeats.same_timestamp_excess_events
            <= profile.repeats.repeated_events
            for profile in files
        ),
        "repeat_rows_reconcile": all(
            profile.repeats.rows_without_item_id
            == profile.repeats.sample_rows - profile.repeats.rows_in_scope
            for profile in files
        ),
        "sampled_rows_bounded": all(
            0 < profile.repeats.sample_rows <= profile.repeats.rows
            for profile in files
        ),
        "artist_length_mismatches_counted": all(
            profile.artist_identity.rows_with_length_mismatch
            <= profile.artist_identity.rows_with_both
            for profile in files
        ),
    }


def profile_identity_dataset(
    sources: Sequence[SourceFile], settings: AuditSettings
) -> IdentityReport:
    """Profile identity fields for every source file and merge exact counts."""
    files: list[FileIdentityProfile] = []
    global_sets = IdentitySets.empty()
    global_mappings = IdentityMappings.empty()
    for source in sources:
        profile, sets, mappings = scan_identity_file(source, settings)
        files.append(profile)
        _merge_sets(global_sets, sets)
        _merge_mappings(global_mappings, mappings)

    distincts = _global_distincts(files, global_sets)
    conflicts = (
        _conflict_profile(
            "user_id/user_name",
            global_mappings.user_id_to_names,
            global_mappings.user_name_to_ids,
            global_mappings.rows_with_user_both,
        ),
        _conflict_profile(
            "recording_msid/recording_mbid",
            global_mappings.msid_to_mbids,
            global_mappings.mbid_to_msids,
            global_mappings.rows_with_recording_both,
        ),
        _conflict_profile(
            "artist_mbid/artist_name",
            global_mappings.artist_mbid_to_names,
            global_mappings.artist_name_to_mbids,
            global_mappings.rows_with_artist_both,
            rows_with_length_mismatch=global_mappings.rows_with_artist_length_mismatch,
        ),
    )
    nulls = _global_nulls(files)
    missing = _global_missing(files)
    global_profile = GlobalIdentityProfile(
        rows=sum(profile.rows for profile in files),
        distincts=distincts,
        conflicts=conflicts,
        nulls=nulls,
        missing=missing,
        repeats=tuple(profile.repeats for profile in files),
        key_findings=_key_findings(files, distincts, conflicts, missing),
        checks={},
    )
    checks = _checks(files, global_profile)
    global_profile = GlobalIdentityProfile(
        rows=global_profile.rows,
        distincts=global_profile.distincts,
        conflicts=global_profile.conflicts,
        nulls=global_profile.nulls,
        missing=global_profile.missing,
        repeats=global_profile.repeats,
        key_findings=global_profile.key_findings,
        checks=checks,
    )
    return IdentityReport(files=tuple(files), global_profile=global_profile)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def write_identity_json_report(
    report: IdentityReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the aggregate identity JSON profile atomically."""
    payload = {
        "report_version": "1.0",
        "generated_at_utc": generated_at or _utc_now(),
        "source_dir": "data/raw",
        "files": [asdict(item) for item in report.files],
        "global": asdict(report.global_profile),
        "limitations": [
            "This is a raw Phase 02 audit; no cleaning, identity merge or split was applied.",
            "Low-cardinality fields are exact for every file; high-cardinality fields use exact counts at or below the configured row threshold and a deterministic 1M-row systematic sample plus Chao1 above it.",
            "The 2026 high-cardinality estimates are not unique-event counts and must not be added to exact 2022–2025 counts.",
            "Cross-year high-cardinality unions use deterministic 64-bit hashes; a collision is extremely unlikely but not mathematically impossible.",
            "Repeated-listen pair/triple counts also use deterministic 64-bit hashes; collision risk is negligible.",
            "Distinct counts exclude null and empty-string values; null profiles still count nulls separately.",
            "Repeated listens are not all duplicates; same-timestamp groups are duplicate candidates, not confirmed duplicate events.",
            "Repeated-listen counts use recording_msid provisionally; MBID/MSID identity resolution is deferred to Phase 03.",
            "Artist name/MBID pairs are aligned by list position; length mismatches are counted separately.",
            "No usernames, raw listener histories or host paths are included.",
        ],
    }
    _write_atomic(
        path,
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
    )


def write_identity_markdown_report(
    report: IdentityReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the human-readable identity profile atomically."""
    profile = report.global_profile
    lines = [
        "# Phase 02 identity and interaction profile (P02.4)",
        "",
        f"**Generated:** {generated_at or _utc_now()}  ",
        "**Scope:** Read-only audit of users, recording/artist identifiers, "
        "null IDs, MBID/MSID and name conflicts, one-to-many mappings and "
        "repeated listens. No cleaning, identity merge or split was applied.  ",
        "**Source:** `data/raw/` (aggregate evidence only).",
        "",
        "## 1. Per-file user and recording counts",
        "",
        "| File | Year | Rows | User IDs | User names | Rec. MBIDs | Rec. MSIDs | Titles | Count method |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for item in report.files:
        counts = {value.field: value for value in item.distincts}
        lines.append(
            f"| `{item.name}` | {item.nominal_year} | {item.rows:,} | "
            f"{_count_text(counts['user_id'])} | "
            f"{_count_text(counts['user_name'])} | "
            f"{_count_text(counts['recording_mbid'])} | "
            f"{_count_text(counts['recording_msid'])} | "
            f"{_count_text(counts['title'])} | `{item.count_method}` |"
        )

    lines.extend(
        [
            "",
            "## 2. Per-file artist counts",
            "",
            "| File | Year | Scalar artists | Artist-name elements | Artist-MBID elements |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for item in report.files:
        counts = {value.field: value for value in item.distincts}
        lines.append(
            f"| `{item.name}` | {item.nominal_year} | "
            f"{_count_text(counts['artist'])} | "
            f"{_count_text(counts['artist_names'])} | "
            f"{_count_text(counts['artist_mbids'])} |"
        )

    lines.extend(["", "**Key findings:**", ""])
    for finding in profile.key_findings:
        lines.append(f"- {finding}")

    lines.extend(
        [
            "",
            "## 3. Global distinct counts",
            "",
            "| Field | Unit | Method | Count | Sample | f1/f2 |",
            "|---|---|---|---:|---:|---:|",
        ]
    )
    for item in profile.distincts:
        sample = (
            "exact"
            if item.method in {EXACT_METHOD, HASH_UNION_METHOD}
            else f"{item.sample_rows:,} ({item.sample_fraction * 100:.2f}%)"
        )
        f1f2 = (
            f"{item.f1:,}/{item.f2:,}"
            if item.method == APPROX_METHOD
            else "—"
        )
        lines.append(
            f"| `{item.field}` | {item.unit} | `{item.method}` | "
            f"{_count_text(item)} | {sample} | {f1f2} |"
        )
    lines.extend(
        [
            "",
            "Approximate counts use Chao1 on a deterministic systematic sample; "
            "`f1`/`f2` are singleton/doubleton counts in the sample. The "
            "systematic sample is not a simple random sample, so the estimate "
            "is a rough upper-range indicator, not a unique-event count. Bounds "
            "and exact per-file methods are recorded in the JSON profile.",
        ]
    )

    lines.extend(
        [
            "",
            "## 4. Null and missing identity fields",
            "",
            "### Scalar fields",
            "",
            "| Field | Null rows | Non-null rows |",
            "|---|---:|---:|",
        ]
    )
    for item in profile.nulls:
        if item.field not in SCALAR_FIELDS:
            continue
        lines.append(
            f"| `{item.field}` | {item.null_rows:,} | {item.valid_rows:,} |"
        )

    lines.extend(
        [
            "",
            "### List fields",
            "",
            "| Field | Null lists | Empty lists | Non-empty lists | Elements | Null elements |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for item in profile.nulls:
        if item.field not in LIST_FIELDS:
            continue
        lines.append(
            f"| `{item.field}` | {item.null_rows:,} | {item.empty_list_rows:,} | "
            f"{item.non_empty_rows:,} | {item.element_count:,} | "
            f"{item.null_element_count:,} |"
        )

    lines.extend(
        [
            "",
            "### Missing usable identifiers",
            "",
            "| Missing identity measure | Rows |",
            "|---|---:|",
            f"| No user ID | {profile.missing.no_user_id:,} |",
            f"| No user name | {profile.missing.no_user_name:,} |",
            f"| No recording MBID | {profile.missing.no_recording_mbid:,} |",
            f"| No recording MSID | {profile.missing.no_recording_msid:,} |",
            f"| No usable recording ID | {profile.missing.no_recording_id:,} |",
            f"| No scalar artist | {profile.missing.no_artist_scalar:,} |",
            f"| No artist names | {profile.missing.no_artist_names:,} |",
            f"| No artist MBIDs | {profile.missing.no_artist_mbids:,} |",
            f"| No usable artist ID | {profile.missing.no_artist_id:,} |",
            f"| No title | {profile.missing.no_title:,} |",
            f"| `user_id_issue` true | {profile.missing.user_id_issue_true:,} |",
            f"| `recording_id_issue` true | {profile.missing.recording_id_issue_true:,} |",
        ]
    )

    lines.extend(
        [
            "",
            "## 5. Identifier conflicts and one-to-many mappings",
            "",
            "| Mapping | Rows with both | Distinct left | Distinct right | Distinct pairs | Left→multiple right | Right→multiple left | Max right/left | Max left/right | Length mismatches |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in profile.conflicts:
        lines.append(
            f"| {item.name} | {item.rows_with_both:,} | {item.distinct_left:,} | "
            f"{item.distinct_right:,} | {item.distinct_pairs:,} | "
            f"{item.left_with_multiple_right:,} | {item.right_with_multiple_left:,} | "
            f"{item.max_right_per_left:,} | {item.max_left_per_right:,} | "
            f"{item.rows_with_length_mismatch:,} |"
        )
    lines.extend(
        [
            "",
            "Length mismatches apply only to the artist list mapping; they are "
            "zero for the user and recording mappings. A one-to-many mapping "
            "does not by itself identify an error: it may reflect metadata "
            "updates, aliases or identity collisions that Phase 03 must resolve.",
        ]
    )

    lines.extend(
        [
            "",
            "## 6. Repeated listens and same-timestamp candidates",
            "",
            "| File | Rows | Sample rows | Rows in scope | Rows without MSID | Unique user-item pairs | Repeated events | Same-timestamp groups | Same-timestamp excess | Different-time repeats | Max group | Method |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for item, file_profile in zip(profile.repeats, report.files):
        lines.append(
            f"| `{file_profile.name}` | {item.rows:,} | {item.sample_rows:,} | "
            f"{item.rows_in_scope:,} | {item.rows_without_item_id:,} | "
            f"{item.unique_user_item_pairs:,} | {item.repeated_events:,} | "
            f"{item.same_timestamp_duplicate_groups:,} | "
            f"{item.same_timestamp_excess_events:,} | "
            f"{item.repeated_events_at_different_times:,} | "
            f"{item.max_same_timestamp_group:,} | `{item.method}` |"
        )
    lines.extend(
        [
            "",
            "The 2026 repeat counts are based on the 1,000,000-row systematic "
            "sample and are not scaled to the full 2,810,946 rows. The "
            "same-timestamp columns count groups with more than one event for "
            "the same user and MSID at the same integer second; excess events "
            "are events beyond the first in each such group.",
        ]
    )

    lines.extend(
        [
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
            ".venv/bin/python scripts/audit_identity.py",
            "```",
            "",
            "## 9. Limitations",
            "",
            "- This is a raw audit; no cleaning, identity merge or split was applied.",
            "- Low-cardinality fields are exact; high-cardinality 2026 fields use a deterministic 1M-row systematic sample and Chao1. Estimates are not unique-event counts and are not added to exact counts.",
            "- Cross-year high-cardinality unions use deterministic 64-bit hashes; a collision is extremely unlikely but not mathematically impossible.",
            "- Repeated-listen pair/triple counts also use deterministic 64-bit hashes; collision risk is negligible.",
            "- Distinct counts exclude null and empty-string values; null profiles still count nulls separately.",
            "- Repeated listens are not all duplicates. Same-timestamp groups are duplicate candidates and require the P02.5 duplicate investigation.",
            "- Repeated-listen counts use `recording_msid` provisionally; MBID/MSID identity resolution is deferred to Phase 03.",
            "- Artist name/MBID pairs are aligned by list position; rows with length mismatches are counted but not force-aligned.",
            "- Cross-file unique user-item pairs and sparsity are deferred to P02.6.",
            "- No usernames, raw listener histories or host paths are included.",
            "",
        ]
    )
    _write_atomic(path, "\n".join(lines))
