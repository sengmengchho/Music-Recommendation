"""Phase 02 temporal audit (P02.3).

Profiles ``timestamp`` (Unix seconds), ``timestamp_utc`` (UTC milliseconds),
invalid-time indicators, year mismatches, actual ranges, same-time groups and
provisional group-safe split cutoffs. Reports contain aggregate evidence only.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc

from src.data.load import (
    AuditSettings,
    DataLoadError,
    SourceFile,
    iter_batches,
    read_metadata,
)

__all__ = [
    "CutoffCandidate",
    "FileTemporalProfile",
    "GlobalTemporalProfile",
    "SameTimeGroup",
    "TemporalReport",
    "build_global_profile",
    "profile_temporal_dataset",
    "scan_temporal_file",
    "write_temporal_json_report",
    "write_temporal_markdown_report",
]


@dataclass(frozen=True)
class FileTemporalProfile:
    """Temporal profile for one source file."""

    name: str
    nominal_year: int
    rows: int
    timestamp_min: int | None
    timestamp_max: int | None
    timestamp_min_utc: str | None
    timestamp_max_utc: str | None
    timestamp_utc_min: str | None
    timestamp_utc_max: str | None
    timestamp_utc_type: str
    null_timestamp: int
    null_timestamp_utc: int
    invalid_timestamp: int
    invalid_timestamp_utc: int
    timestamp_issue_true: int
    timestamp_utc_mismatch: int
    mismatch_with_issue_true: int
    mismatch_with_issue_false: int
    issue_true_without_mismatch: int
    year_mismatch_rows: int
    rows_by_utc_year: dict[int, int]
    rows_by_utc_month: dict[int, int]
    top_days: tuple[tuple[str, int], ...]
    unique_timestamps: int


@dataclass(frozen=True)
class SameTimeGroup:
    """One timestamp value shared by multiple events."""

    timestamp: int
    timestamp_utc: str
    count: int


@dataclass(frozen=True)
class CutoffCandidate:
    """A provisional group-safe split boundary."""

    split: str
    start_utc: str
    end_utc: str
    rows: int
    fraction: float


@dataclass(frozen=True)
class GlobalTemporalProfile:
    """Dataset-level temporal profile."""

    rows: int
    valid_timestamp_rows: int
    unique_timestamps: int
    same_time_groups: int
    events_in_same_time_groups: int
    max_group_size: int
    top_groups: tuple[SameTimeGroup, ...]
    rows_by_utc_year: dict[int, int]
    rows_by_utc_month: dict[int, int]
    first_event_utc: str | None
    last_event_utc: str | None
    null_timestamp: int
    null_timestamp_utc: int
    invalid_timestamp: int
    invalid_timestamp_utc: int
    timestamp_issue_true: int
    timestamp_utc_mismatch: int
    year_mismatch_rows: int
    cutoffs: tuple[CutoffCandidate, ...]
    cutoff_method: str


@dataclass(frozen=True)
class TemporalReport:
    """Files plus the dataset-level temporal profile."""

    files: tuple[FileTemporalProfile, ...]
    global_profile: GlobalTemporalProfile


def _iso_from_seconds(value: int | None) -> str | None:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _iso_from_datetime(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _merge_counter(target: Counter[int], values: pa.Array) -> None:
    if len(values):
        for item in pc.value_counts(values).to_pylist():
            target[int(item["values"])] += int(item["counts"])


def _nominal_year(name: str) -> int:
    match = re.search(r"(\d{4})", name)
    if not match:
        raise DataLoadError(f"Cannot determine nominal year from filename: {name}")
    return int(match.group(1))


def scan_temporal_file(
    source: SourceFile, settings: AuditSettings
) -> tuple[FileTemporalProfile, np.ndarray]:
    """Scan one file and return its temporal profile plus valid timestamps."""
    metadata = read_metadata(source)
    nominal_year = _nominal_year(source.name)

    timestamp_type = metadata.schema.field("timestamp").type
    utc_field_type = metadata.schema.field("timestamp_utc").type
    issue_type = metadata.schema.field("timestamp_issue").type
    if not pa.types.is_integer(timestamp_type):
        raise DataLoadError(
            f"'timestamp' must be an integer epoch in {source.name}; "
            f"found {timestamp_type}"
        )
    if not (
        pa.types.is_timestamp(utc_field_type)
        and utc_field_type.tz in {"UTC", "Etc/UTC"}
    ):
        raise DataLoadError(
            f"'timestamp_utc' must be a UTC timestamp in {source.name}; "
            f"found {utc_field_type}"
        )
    if not pa.types.is_boolean(issue_type):
        raise DataLoadError(
            f"'timestamp_issue' must be boolean in {source.name}; found {issue_type}"
        )

    timestamp_min: int | None = None
    timestamp_max: int | None = None
    utc_min: datetime | None = None
    utc_max: datetime | None = None
    utc_type = ""

    rows = 0
    null_timestamp = 0
    null_timestamp_utc = 0
    invalid_timestamp = 0
    invalid_timestamp_utc = 0
    issue_true = 0
    mismatch = 0
    mismatch_issue_true = 0
    mismatch_issue_false = 0
    issue_true_without_mismatch = 0
    year_mismatch_rows = 0
    rows_by_year: Counter[int] = Counter()
    rows_by_month: Counter[int] = Counter()
    rows_by_day: Counter[str] = Counter()
    valid_chunks: list[np.ndarray] = []

    for batch in iter_batches(
        source,
        ["timestamp", "timestamp_utc", "timestamp_issue"],
        batch_size=settings.batch_size,
        use_threads=settings.io_threads > 1,
    ):
        timestamps = batch.column(0)
        utc = batch.column(1)
        issue = batch.column(2)
        utc_type = str(utc.type)
        rows += len(timestamps)

        null_timestamp += timestamps.null_count
        null_timestamp_utc += utc.null_count
        invalid_timestamp += int(
            pc.sum(pc.less_equal(timestamps, 0)).as_py() or 0
        )
        utc_ms = pc.cast(utc, pa.int64())
        invalid_timestamp_utc += int(pc.sum(pc.less_equal(utc_ms, 0)).as_py() or 0)

        issue_mask = pc.fill_null(issue, False)
        issue_true += int(pc.sum(pc.cast(issue_mask, pa.int64())).as_py() or 0)

        both_valid = pc.and_(pc.is_valid(timestamps), pc.is_valid(utc_ms))
        mismatch_mask = pc.fill_null(
            pc.and_(both_valid, pc.not_equal(pc.multiply(timestamps, 1000), utc_ms)),
            False,
        )
        batch_mismatch = int(pc.sum(mismatch_mask).as_py() or 0)
        batch_mismatch_issue_true = int(
            pc.sum(pc.and_(mismatch_mask, issue_mask)).as_py() or 0
        )
        mismatch += batch_mismatch
        mismatch_issue_true += batch_mismatch_issue_true
        mismatch_issue_false += batch_mismatch - batch_mismatch_issue_true
        issue_true_without_mismatch += (
            int(pc.sum(pc.cast(issue_mask, pa.int64())).as_py() or 0)
            - batch_mismatch_issue_true
        )

        utc_year = pc.year(utc)
        year_mismatch_rows += int(
            pc.sum(
                pc.fill_null(
                    pc.and_(
                        pc.is_valid(utc_year),
                        pc.not_equal(utc_year, nominal_year),
                    ),
                    False,
                )
            ).as_py()
            or 0
        )
        _merge_counter(rows_by_year, utc_year.drop_null())
        _merge_counter(rows_by_month, pc.month(utc).drop_null())

        batch_min = pc.min(timestamps).as_py()
        batch_max = pc.max(timestamps).as_py()
        if batch_min is not None:
            timestamp_min = batch_min if timestamp_min is None else min(timestamp_min, batch_min)
        if batch_max is not None:
            timestamp_max = batch_max if timestamp_max is None else max(timestamp_max, batch_max)
        batch_utc_min = pc.min(utc).as_py()
        batch_utc_max = pc.max(utc).as_py()
        if batch_utc_min is not None:
            utc_min = batch_utc_min if utc_min is None else min(utc_min, batch_utc_min)
        if batch_utc_max is not None:
            utc_max = batch_utc_max if utc_max is None else max(utc_max, batch_utc_max)

        valid_mask = pc.fill_null(pc.greater(timestamps, 0), False)
        valid = timestamps.filter(valid_mask)
        if len(valid):
            valid_chunks.append(valid.to_numpy(zero_copy_only=False))
            days = pc.cast(
                pc.cast(valid, pa.timestamp("s", tz="UTC")), pa.date32()
            )
            for item in pc.value_counts(days.drop_null()).to_pylist():
                rows_by_day[str(item["values"])] += int(item["counts"])

    if rows != metadata.rows:
        raise DataLoadError(
            f"Scanned {rows} temporal rows in {source.name}, expected {metadata.rows}"
        )
    valid_timestamps = (
        np.concatenate(valid_chunks).astype(np.int64, copy=False)
        if valid_chunks
        else np.array([], dtype=np.int64)
    )

    profile = FileTemporalProfile(
        name=source.name,
        nominal_year=nominal_year,
        rows=rows,
        timestamp_min=timestamp_min,
        timestamp_max=timestamp_max,
        timestamp_min_utc=_iso_from_seconds(timestamp_min),
        timestamp_max_utc=_iso_from_seconds(timestamp_max),
        timestamp_utc_min=_iso_from_datetime(utc_min),
        timestamp_utc_max=_iso_from_datetime(utc_max),
        timestamp_utc_type=utc_type,
        null_timestamp=null_timestamp,
        null_timestamp_utc=null_timestamp_utc,
        invalid_timestamp=invalid_timestamp,
        invalid_timestamp_utc=invalid_timestamp_utc,
        timestamp_issue_true=issue_true,
        timestamp_utc_mismatch=mismatch,
        mismatch_with_issue_true=mismatch_issue_true,
        mismatch_with_issue_false=mismatch_issue_false,
        issue_true_without_mismatch=issue_true_without_mismatch,
        year_mismatch_rows=year_mismatch_rows,
        rows_by_utc_year=dict(sorted(rows_by_year.items())),
        rows_by_utc_month=dict(sorted(rows_by_month.items())),
        top_days=tuple(
            sorted(rows_by_day.items(), key=lambda item: (-item[1], item[0]))[:10]
        ),
        unique_timestamps=int(len(np.unique(valid_timestamps))),
    )
    return profile, valid_timestamps


def _candidate_cutoffs(
    values: np.ndarray, counts: np.ndarray
) -> tuple[CutoffCandidate, ...]:
    total = int(counts.sum())
    if total == 0:
        return ()
    cumulative = np.cumsum(counts)
    train_idx = int(np.searchsorted(cumulative, 0.8 * total, side="right") - 1)
    train_idx = max(0, min(train_idx, len(values) - 1))
    validation_idx = int(
        np.searchsorted(cumulative, 0.9 * total, side="right") - 1
    )
    validation_idx = max(0, min(validation_idx, len(values) - 1))
    if validation_idx <= train_idx:
        validation_idx = min(train_idx + 1, len(values) - 1)

    train_rows = int(cumulative[train_idx])
    validation_rows = int(cumulative[validation_idx] - cumulative[train_idx])
    test_rows = total - int(cumulative[validation_idx])

    def candidate(split: str, start_idx: int | None, end_idx: int | None, rows: int) -> CutoffCandidate:
        start = _iso_from_seconds(int(values[start_idx])) if start_idx is not None else "—"
        end = _iso_from_seconds(int(values[end_idx])) if end_idx is not None else "—"
        return CutoffCandidate(
            split=split,
            start_utc=start or "—",
            end_utc=end or "—",
            rows=rows,
            fraction=rows / total,
        )

    cutoffs = [
        candidate("train", 0, train_idx, train_rows),
    ]
    if train_idx + 1 <= validation_idx:
        cutoffs.append(
            candidate("validation", train_idx + 1, validation_idx, validation_rows)
        )
    else:
        cutoffs.append(
            CutoffCandidate("validation", "—", "—", 0, 0.0)
        )
    if validation_idx + 1 < len(values):
        cutoffs.append(
            candidate("test", validation_idx + 1, len(values) - 1, test_rows)
        )
    else:
        cutoffs.append(CutoffCandidate("test", "—", "—", 0, 0.0))
    return tuple(cutoffs)


def build_global_profile(
    files: Sequence[FileTemporalProfile],
    timestamp_arrays: Sequence[np.ndarray],
) -> GlobalTemporalProfile:
    """Build the dataset-level profile from per-file results."""
    all_timestamps = (
        np.concatenate(timestamp_arrays).astype(np.int64, copy=False)
        if timestamp_arrays
        else np.array([], dtype=np.int64)
    )
    values, counts = np.unique(all_timestamps, return_counts=True)
    total = int(counts.sum()) if len(counts) else 0
    same_time_groups = int(np.sum(counts > 1)) if len(counts) else 0
    events_in_groups = int(counts[counts > 1].sum()) if len(counts) else 0
    max_group_size = int(counts.max()) if len(counts) else 0

    top_groups: list[SameTimeGroup] = []
    if len(counts):
        top_count = min(10, len(counts))
        top_indices = np.argpartition(counts, -top_count)[-top_count:]
        top_indices = top_indices[np.argsort(counts[top_indices])[::-1]]
        for index in top_indices:
            top_groups.append(
                SameTimeGroup(
                    timestamp=int(values[index]),
                    timestamp_utc=_iso_from_seconds(int(values[index])) or "—",
                    count=int(counts[index]),
                )
            )

    rows_by_year: Counter[int] = Counter()
    rows_by_month: Counter[int] = Counter()
    for profile in files:
        rows_by_year.update(profile.rows_by_utc_year)
        rows_by_month.update(profile.rows_by_utc_month)

    cutoffs = _candidate_cutoffs(values, counts) if len(values) else ()
    return GlobalTemporalProfile(
        rows=sum(profile.rows for profile in files),
        valid_timestamp_rows=total,
        unique_timestamps=int(len(values)),
        same_time_groups=same_time_groups,
        events_in_same_time_groups=events_in_groups,
        max_group_size=max_group_size,
        top_groups=tuple(top_groups),
        rows_by_utc_year=dict(sorted(rows_by_year.items())),
        rows_by_utc_month=dict(sorted(rows_by_month.items())),
        first_event_utc=_iso_from_seconds(int(values[0])) if len(values) else None,
        last_event_utc=_iso_from_seconds(int(values[-1])) if len(values) else None,
        null_timestamp=sum(profile.null_timestamp for profile in files),
        null_timestamp_utc=sum(profile.null_timestamp_utc for profile in files),
        invalid_timestamp=sum(profile.invalid_timestamp for profile in files),
        invalid_timestamp_utc=sum(profile.invalid_timestamp_utc for profile in files),
        timestamp_issue_true=sum(profile.timestamp_issue_true for profile in files),
        timestamp_utc_mismatch=sum(profile.timestamp_utc_mismatch for profile in files),
        year_mismatch_rows=sum(profile.year_mismatch_rows for profile in files),
        cutoffs=cutoffs,
        cutoff_method=(
            "Global chronological split using distinct timestamp groups. The train "
            "boundary is the last whole group at or below 80% of valid timestamps; "
            "the validation boundary is the last whole group at or below 90%. If "
            "the 90% boundary equals the 80% boundary, validation advances by one "
            "group so it is not empty. Final cutoffs are set in P03.5 after cleaning "
            "and exclusions."
        ),
    )


def profile_temporal_dataset(
    sources: Sequence[SourceFile], settings: AuditSettings
) -> TemporalReport:
    """Profile timestamps for every source file."""
    files = []
    arrays = []
    for source in sources:
        profile, timestamps = scan_temporal_file(source, settings)
        files.append(profile)
        arrays.append(timestamps)
    return TemporalReport(
        files=tuple(files),
        global_profile=build_global_profile(files, arrays),
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def _checks(report: TemporalReport) -> dict[str, bool]:
    profile = report.global_profile
    return {
        "all_files_use_utc_timestamp": all(
            "UTC" in item.timestamp_utc_type for item in report.files
        ),
        "timestamp_utc_mismatch_zero": profile.timestamp_utc_mismatch == 0,
        "invalid_timestamp_zero": profile.invalid_timestamp == 0,
        "invalid_timestamp_utc_zero": profile.invalid_timestamp_utc == 0,
        "year_mismatch_zero": profile.year_mismatch_rows == 0,
        "same_time_groups_identified": profile.unique_timestamps > 0,
        "cutoffs_cover_valid_rows": sum(item.rows for item in profile.cutoffs)
        == profile.valid_timestamp_rows,
    }


def _key_findings(report: TemporalReport) -> tuple[str, ...]:
    """Return concise, data-derived findings for the temporal report."""
    profile = report.global_profile
    findings: list[str] = []
    if (
        profile.null_timestamp == 0
        and profile.invalid_timestamp == 0
        and profile.timestamp_utc_mismatch == 0
        and profile.year_mismatch_rows == 0
    ):
        findings.append(
            f"All {profile.rows:,} rows have non-null, positive timestamps; "
            "timestamp and timestamp_utc agree and no year mismatches were found."
        )
    else:
        findings.append(
            f"Timestamp checks: {profile.null_timestamp:,} null, "
            f"{profile.invalid_timestamp:,} non-positive, "
            f"{profile.timestamp_utc_mismatch:,} timestamp/UTC mismatches and "
            f"{profile.year_mismatch_rows:,} year mismatches."
        )
    if profile.first_event_utc and profile.last_event_utc:
        findings.append(
            f"The dataset spans {profile.first_event_utc} to "
            f"{profile.last_event_utc}."
        )
    findings.append(
        f"{profile.unique_timestamps:,} distinct timestamps form "
        f"{profile.same_time_groups:,} same-time groups covering "
        f"{profile.events_in_same_time_groups:,} events; the largest group has "
        f"{profile.max_group_size:,} events."
    )
    for item in report.files:
        if not item.top_days or not item.rows:
            continue
        day, count = item.top_days[0]
        share = count / item.rows
        if share >= 0.10:
            findings.append(
                f"The largest UTC day in {item.nominal_year} is {day} with "
                f"{count:,} rows ({share:.1%} of that file)."
            )
    test = next((item for item in profile.cutoffs if item.split == "test"), None)
    if test and test.start_utc != "—" and test.end_utc != "—":
        start = datetime.fromisoformat(test.start_utc)
        end = datetime.fromisoformat(test.end_utc)
        hours = (end - start).total_seconds() / 3600
        if hours < 24 * 7:
            findings.append(
                f"The provisional row-based 80/10/10 cutoffs produce a test "
                f"window of {hours:.1f} hours ({test.start_utc} to "
                f"{test.end_utc}); P02.8/P03.5 must evaluate time-based or "
                "minimum-window cutoffs."
            )
    return tuple(findings)


def write_temporal_json_report(
    report: TemporalReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the aggregate temporal JSON profile atomically."""
    payload = {
        "report_version": "1.0",
        "generated_at_utc": generated_at or _utc_now(),
        "source_dir": "data/raw",
        "files": [asdict(item) for item in report.files],
        "global": asdict(report.global_profile),
        "key_findings": list(_key_findings(report)),
        "checks": _checks(report),
        "limitations": [
            "This is a raw Phase 02 audit; invalid or excluded rows have not been removed.",
            "Candidate cutoffs are provisional and must be recomputed after P03 cleaning.",
            "Same-time groups use the integer timestamp (seconds); sub-second ordering is not available.",
            "The timestamp_issue flag is a provided indicator; a false value does not guarantee validity.",
            "All temporal analysis is in UTC; no local-time field is present.",
            "No usernames or raw listener histories are included.",
        ],
    }
    _write_atomic(
        path,
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
    )


def _md_escape(value: str) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("`", "'")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def _year_label(profile: FileTemporalProfile) -> str:
    return str(profile.nominal_year)


def write_temporal_markdown_report(
    report: TemporalReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the human-readable temporal profile atomically."""
    profile = report.global_profile
    lines = [
        "# Phase 02 temporal profile (P02.3)",
        "",
        f"**Generated:** {generated_at or _utc_now()}  ",
        "**Scope:** Read-only audit of `timestamp`, `timestamp_utc`, time zones, "
        "invalid values, year mismatches, ranges and same-time groups. No cleaning "
        "or splitting was applied.  ",
        "**Source:** `data/raw/` (aggregate evidence only).",
        "",
        "## 1. Per-file summary",
        "",
        "| File | Nominal year | Rows | First event UTC | Last event UTC | Unique timestamps | Null timestamp | Null UTC | Invalid timestamp | Invalid UTC | Issue true | UTC mismatch | Year mismatch |",
        "|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in report.files:
        lines.append(
            f"| `{item.name}` | {item.nominal_year} | {item.rows:,} | "
            f"{item.timestamp_min_utc or '—'} | {item.timestamp_max_utc or '—'} | "
            f"{item.unique_timestamps:,} | {item.null_timestamp:,} | "
            f"{item.null_timestamp_utc:,} | {item.invalid_timestamp:,} | "
            f"{item.invalid_timestamp_utc:,} | {item.timestamp_issue_true:,} | "
            f"{item.timestamp_utc_mismatch:,} | {item.year_mismatch_rows:,} |"
        )

    lines.extend(["", "**Key findings:**", ""])
    for finding in _key_findings(report):
        lines.append(f"- {finding}")

    lines.extend(
        [
            "",
            "## 2. Global summary",
            "",
            "| Measure | Value |",
            "|---|---:|",
            f"| Rows | {profile.rows:,} |",
            f"| Valid timestamps | {profile.valid_timestamp_rows:,} |",
            f"| Unique timestamps | {profile.unique_timestamps:,} |",
            f"| Same-time groups (>1 event) | {profile.same_time_groups:,} |",
            f"| Events in same-time groups | {profile.events_in_same_time_groups:,} |",
            f"| Largest group | {profile.max_group_size:,} |",
            f"| First event UTC | {profile.first_event_utc or '—'} |",
            f"| Last event UTC | {profile.last_event_utc or '—'} |",
            f"| Timestamp issue true | {profile.timestamp_issue_true:,} |",
            f"| Timestamp/UTC mismatches | {profile.timestamp_utc_mismatch:,} |",
            f"| Year mismatches | {profile.year_mismatch_rows:,} |",
        ]
    )

    lines.extend(
        [
            "",
            "## 3. Distribution by UTC year",
            "",
            "| Year | " + " | ".join(_year_label(item) for item in report.files) + " | Total |",
            "|---|" + "---:|" * len(report.files) + "---:|",
        ]
    )
    all_years = sorted(
        set(profile.rows_by_utc_year)
        | {year for item in report.files for year in item.rows_by_utc_year}
    )
    for year in all_years:
        cells = [f"{item.rows_by_utc_year.get(year, 0):,}" for item in report.files]
        lines.append(
            f"| {year} | " + " | ".join(cells) + f" | {profile.rows_by_utc_year.get(year, 0):,} |"
        )

    lines.extend(
        [
            "",
            "## 4. Distribution by UTC month (all years)",
            "",
            "| Month | Rows |",
            "|---:|---:|",
        ]
    )
    for month in range(1, 13):
        lines.append(f"| {month} | {profile.rows_by_utc_month.get(month, 0):,} |")

    lines.extend(
        [
            "",
            "## 5. Same-time groups and top UTC days",
            "",
            "### Largest same-time groups",
            "",
            "| Rank | UTC timestamp | Events |",
            "|---:|---|---:|",
        ]
    )
    for rank, group in enumerate(profile.top_groups, start=1):
        lines.append(f"| {rank} | {group.timestamp_utc} | {group.count:,} |")

    lines.extend(
        [
            "",
            "### Top UTC days by file",
            "",
            "| File | Rank | UTC day | Rows | Share of file |",
            "|---|---:|---|---:|---:|",
        ]
    )
    for item in report.files:
        for rank, (day, count) in enumerate(item.top_days[:5], start=1):
            share = count / item.rows if item.rows else 0.0
            lines.append(
                f"| `{item.name}` | {rank} | {day} | {count:,} | "
                f"{share * 100:.2f}% |"
            )

    lines.extend(
        [
            "",
            "## 6. Provisional group-safe cutoffs",
            "",
            "| Split | Start UTC | End UTC | Rows | Fraction |",
            "|---|---|---|---:|---:|",
        ]
    )
    for cutoff in profile.cutoffs:
        lines.append(
            f"| {cutoff.split} | {cutoff.start_utc} | {cutoff.end_utc} | "
            f"{cutoff.rows:,} | {cutoff.fraction * 100:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 7. Proposed cutoff method",
            "",
            f"{_md_escape(profile.cutoff_method)}",
            "",
            "## 8. Checks",
            "",
            "| Check | Result |",
            "|---|---|",
        ]
    )
    for name, passed in _checks(report).items():
        lines.append(f"| `{name}` | {'PASS' if passed else 'FAIL'} |")

    lines.extend(
        [
            "",
            "## 9. Reproduce",
            "",
            "```bash",
            ".venv/bin/python scripts/audit_temporal.py",
            "```",
            "",
            "## 10. Limitations",
            "",
            "- This is a raw audit; invalid or excluded rows have not been removed.",
            "- Candidate cutoffs are provisional and must be recomputed after P03 cleaning.",
            "- Same-time groups use the integer timestamp (seconds); sub-second ordering is not available.",
            "- The `timestamp_issue` flag is a provided indicator; a false value does not guarantee validity.",
            "- All temporal analysis is in UTC; no local-time field is present.",
            "- Top UTC days are capped at five per file in Markdown and ten in JSON; full daily histograms are not stored.",
            "- The 2026 concentration is a reported finding, not a cleaning decision; P02.5/P02.7/P02.8 must investigate it before the split is frozen.",
            "- No usernames or listener histories are included.",
            "",
        ]
    )
    _write_atomic(path, "\n".join(lines))
