"""Phase 02 source-file and ``tags`` profiling (P02.2).

The profiler reads footer metadata, scalar null counts from Parquet statistics
and an exact bounded scan of ``tags``. Reports contain aggregate evidence only:
no usernames, raw listener histories or host paths.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.data.load import (
    AuditSettings,
    DataLoadError,
    SourceFile,
    iter_batches,
    read_metadata,
)

__all__ = [
    "ColumnProfile",
    "FileProfile",
    "Reconciliation",
    "SchemaDifference",
    "TagsProfile",
    "common_representation",
    "profile_dataset",
    "profile_file",
    "profile_tags",
    "schema_differences",
    "write_json_report",
    "write_markdown_report",
]


@dataclass(frozen=True)
class ColumnProfile:
    """Null/type profile for one top-level field."""

    name: str
    arrow_type: str
    physical_type: str
    logical_type: str
    nullable: bool
    null_count: int | None
    null_fraction: float | None
    method: str


@dataclass(frozen=True)
class TagsProfile:
    """Exact row-level profile of the ``tags`` field."""

    rows: int
    null_rows: int
    empty_list_rows: int
    non_empty_rows: int
    element_count: int
    null_element_count: int
    distinct_tags: int
    top_tags: tuple[tuple[str, int], ...]
    length_histogram: dict[int, int]
    arrow_type: str
    physical_type: str
    logical_type: str
    method: str


@dataclass(frozen=True)
class Reconciliation:
    """Row reconciliation for one source file."""

    footer_rows: int
    row_group_sum: int
    scanned_rows: int
    matches: bool


@dataclass(frozen=True)
class FileProfile:
    """Aggregate profile for one source file."""

    name: str
    rows: int
    row_groups: int
    row_group_rows: tuple[int, ...]
    created_by: str | None
    format_version: str
    columns: tuple[ColumnProfile, ...]
    tags: TagsProfile
    reconciliation: Reconciliation


@dataclass(frozen=True)
class SchemaDifference:
    """A field whose Arrow type differs across source files."""

    field: str
    types_by_file: dict[str, str]
    proposed_common_type: str
    rationale: str


def _logical_type(column: Any) -> str:
    return str(column.logical_type) if column.logical_type is not None else ""


def _leaf_index(parquet_schema: Any, field_name: str) -> int:
    for index in range(len(parquet_schema)):
        column = parquet_schema.column(index)
        if column.path == field_name or column.path.startswith(f"{field_name}."):
            return index
    raise DataLoadError(f"Missing Parquet column for field: {field_name}")


def _leaf_column(parquet_schema: Any, field_name: str) -> Any:
    return parquet_schema.column(_leaf_index(parquet_schema, field_name))


def _is_nested_type(dtype: pa.DataType) -> bool:
    return (
        pa.types.is_list(dtype)
        or pa.types.is_large_list(dtype)
        or pa.types.is_fixed_size_list(dtype)
        or pa.types.is_struct(dtype)
        or pa.types.is_map(dtype)
    )


def _scalar_null_count(parquet_metadata: Any, parquet_schema: Any, field_name: str) -> int | None:
    index = _leaf_index(parquet_schema, field_name)
    total = 0
    for row_group in range(parquet_metadata.num_row_groups):
        statistics = parquet_metadata.row_group(row_group).column(index).statistics
        if statistics is None or statistics.null_count is None:
            return None
        total += statistics.null_count
    return total


def profile_tags(
    source: SourceFile,
    metadata: Any,
    parquet_schema: Any,
    settings: AuditSettings,
) -> TagsProfile:
    """Scan ``tags`` exactly and profile nulls, empty lists, lengths and values."""
    field_index = metadata.schema.get_field_index("tags")
    if field_index < 0:
        raise DataLoadError(f"Missing 'tags' field in {source.name}")
    tags_type = metadata.schema.field(field_index).type
    leaf = _leaf_column(parquet_schema, "tags")

    counter: Counter[str] = Counter()
    length_histogram: Counter[int] = Counter()
    rows = 0
    null_rows = 0
    empty_list_rows = 0
    non_empty_rows = 0
    element_count = 0
    null_element_count = 0

    for batch in iter_batches(
        source,
        ["tags"],
        batch_size=settings.batch_size,
        use_threads=settings.io_threads > 1,
    ):
        tags = batch.column(0)
        rows += len(tags)

        if pa.types.is_null(tags.type):
            null_rows += len(tags)
            continue

        if not (pa.types.is_list(tags.type) or pa.types.is_large_list(tags.type)):
            raise DataLoadError(
                f"Unexpected 'tags' type in {source.name}: {tags.type}; "
                "expected null or list<string>"
            )

        null_rows += tags.null_count
        lengths = pc.list_value_length(tags)
        empty = pc.sum(pc.equal(lengths, 0)).as_py() or 0
        non_empty = pc.sum(pc.greater(lengths, 0)).as_py() or 0
        empty_list_rows += int(empty)
        non_empty_rows += int(non_empty)
        if tags.null_count + int(empty) + int(non_empty) != len(tags):
            raise DataLoadError(f"Row-level tags reconciliation failed in {source.name}")

        flat = pc.list_flatten(tags)
        element_count += len(flat)
        null_element_count += flat.null_count
        non_null_flat = pc.drop_null(flat)
        if len(non_null_flat):
            for item in pc.value_counts(non_null_flat).to_pylist():
                counter[str(item["values"])] += int(item["counts"])

        valid_lengths = lengths.drop_null()
        if len(valid_lengths):
            for item in pc.value_counts(valid_lengths).to_pylist():
                length_histogram[int(item["values"])] += int(item["counts"])

    if rows != metadata.rows:
        raise DataLoadError(
            f"Scanned {rows} tags rows in {source.name}, expected {metadata.rows}"
        )
    if null_rows + empty_list_rows + non_empty_rows != rows:
        raise DataLoadError(f"Tags row totals do not reconcile in {source.name}")
    expected_elements = sum(length * count for length, count in length_histogram.items())
    if element_count != expected_elements:
        raise DataLoadError(
            f"Tags element totals do not reconcile in {source.name}: "
            f"{element_count} != {expected_elements}"
        )

    top_tags = tuple(
        sorted(counter.items(), key=lambda item: (-item[1], item[0]))[:20]
    )
    return TagsProfile(
        rows=rows,
        null_rows=null_rows,
        empty_list_rows=empty_list_rows,
        non_empty_rows=non_empty_rows,
        element_count=element_count,
        null_element_count=null_element_count,
        distinct_tags=len(counter),
        top_tags=top_tags,
        length_histogram=dict(sorted(length_histogram.items())),
        arrow_type=str(tags_type),
        physical_type=leaf.physical_type,
        logical_type=_logical_type(leaf),
        method="exact scan" if not pa.types.is_null(tags_type) else "exact scan (null type)",
    )


def profile_file(source: SourceFile, settings: AuditSettings) -> FileProfile:
    """Profile one source file from footer metadata and a bounded tags scan."""
    metadata = read_metadata(source)
    parquet = pq.ParquetFile(source.path)
    try:
        parquet_metadata = parquet.metadata
        parquet_schema = parquet.schema
    finally:
        parquet.close()

    tags_profile = profile_tags(source, metadata, parquet_schema, settings)
    row_group_rows = tuple(
        parquet_metadata.row_group(index).num_rows
        for index in range(parquet_metadata.num_row_groups)
    )

    columns = []
    for field in metadata.schema:
        leaf = _leaf_column(parquet_schema, field.name)
        nested = _is_nested_type(field.type)
        null_count = None if nested else _scalar_null_count(
            parquet_metadata, parquet_schema, field.name
        )
        method = (
            "statistics"
            if null_count is not None
            else ("nested_leaf_statistics_not_row_level" if nested else "not_available")
        )
        if field.name == "tags":
            null_count = tags_profile.null_rows
            method = "scan"
        null_fraction = null_count / metadata.rows if null_count is not None else None
        columns.append(
            ColumnProfile(
                name=field.name,
                arrow_type=str(field.type),
                physical_type=leaf.physical_type,
                logical_type=_logical_type(leaf),
                nullable=field.nullable,
                null_count=null_count,
                null_fraction=null_fraction,
                method=method,
            )
        )

    reconciliation = Reconciliation(
        footer_rows=metadata.rows,
        row_group_sum=sum(row_group_rows),
        scanned_rows=tags_profile.rows,
        matches=(
            metadata.rows == sum(row_group_rows) == tags_profile.rows
        ),
    )
    if not reconciliation.matches:
        raise DataLoadError(
            f"Row reconciliation failed for {source.name}: {reconciliation}"
        )

    return FileProfile(
        name=source.name,
        rows=metadata.rows,
        row_groups=metadata.row_groups,
        row_group_rows=row_group_rows,
        created_by=metadata.created_by,
        format_version=parquet_metadata.format_version,
        columns=tuple(columns),
        tags=tags_profile,
        reconciliation=reconciliation,
    )


def profile_dataset(
    sources: Sequence[SourceFile], settings: AuditSettings
) -> tuple[FileProfile, ...]:
    """Profile every source file in configured order."""
    return tuple(profile_file(source, settings) for source in sources)


def _propose_common_type(
    field: str, types_by_file: Mapping[str, str]
) -> tuple[str, str]:
    unique = set(types_by_file.values())
    if "missing" in unique:
        return "requires manual review", "Field is missing from at least one source file."
    if unique == {"string", "large_string"}:
        return "large_string", "Widening string to large_string is lossless."
    if unique == {"null", "list<element: string>"}:
        return (
            "list<element: string>",
            "2022–2025 are null-only; 2026 is list<string>. Preserve null versus "
            "empty; do not cast null to an empty list.",
        )
    if "null" in unique and len(unique) == 2:
        other = next(value for value in unique if value != "null")
        return other, "Null-only years widen to the non-null type; null remains null."
    if field in {"recording_mbid", "spotify_reference"} and unique == {"string", "large_string"}:
        return "large_string", "2026 uses large_string; widening is lossless."
    numeric_order = {
        "int8": 1,
        "int16": 2,
        "int32": 3,
        "int64": 4,
        "uint8": 1,
        "uint16": 2,
        "uint32": 3,
        "uint64": 4,
        "float": 5,
        "double": 6,
    }
    if unique and unique <= set(numeric_order):
        widest = max(unique, key=lambda value: numeric_order[value])
        return widest, "Numeric widening to the widest observed type."
    return "requires manual review", f"Unhandled type combination: {sorted(unique)}."


def schema_differences(profiles: Sequence[FileProfile]) -> tuple[SchemaDifference, ...]:
    """Return fields whose Arrow types differ across source files."""
    if not profiles:
        return ()
    differences = []
    for column in profiles[0].columns:
        types_by_file = {}
        for profile in profiles:
            match = next(
                (item for item in profile.columns if item.name == column.name), None
            )
            types_by_file[profile.name] = match.arrow_type if match else "missing"
        if len(set(types_by_file.values())) <= 1:
            continue
        proposed, rationale = _propose_common_type(column.name, types_by_file)
        differences.append(
            SchemaDifference(
                field=column.name,
                types_by_file=types_by_file,
                proposed_common_type=proposed,
                rationale=rationale,
            )
        )
    return tuple(differences)


def common_representation(profiles: Sequence[FileProfile]) -> dict[str, str]:
    """Return the proposed common Arrow type for every field."""
    if not profiles:
        return {}
    differences = {item.field: item for item in schema_differences(profiles)}
    representation = {}
    for column in profiles[0].columns:
        difference = differences.get(column.name)
        representation[column.name] = (
            difference.proposed_common_type if difference else column.arrow_type
        )
    return representation


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def write_json_report(
    profiles: Sequence[FileProfile],
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the aggregate JSON profile atomically."""
    payload = {
        "report_version": "1.0",
        "generated_at_utc": generated_at or _utc_now(),
        "source_dir": "data/raw",
        "files": [asdict(profile) for profile in profiles],
        "schema_differences": [asdict(item) for item in schema_differences(profiles)],
        "common_representation": common_representation(profiles),
        "limitations": [
            "Scalar null counts come from Parquet footer statistics.",
            "Nested list columns artist_names and artist_mbids expose leaf statistics, "
            "not row-level null counts; those are deferred to P02.4/P02.5.",
            "The tags profile is an exact bounded scan; top tags are aggregate values.",
            "No cleaning, identity resolution or temporal splitting was applied.",
            "No usernames or raw listener histories are included.",
        ],
    }
    _write_atomic(
        path,
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
    )


_MD_TAG_REDACTIONS = (
    (re.compile(r"https?://\S+", re.IGNORECASE), "<url>"),
    (re.compile(r"/mnt/[a-z](?:/[^\s]*)?", re.IGNORECASE), "<path>"),
    (re.compile(r"/(?:home|root|Users)/[^\s]+"), "<path>"),
    (re.compile(r"\b[A-Za-z]:\\[^\s]+"), "<path>"),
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


def _safe_tag(value: str) -> str:
    text = str(value)
    for pattern, replacement in _MD_TAG_REDACTIONS:
        text = pattern.sub(replacement, text)
    return _md_escape(text)


def _short_type(value: str) -> str:
    return {
        "null": "null",
        "string": "string",
        "large_string": "large_string",
        "list<element: string>": "list<string>",
    }.get(value, value)


def _fraction(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.2f}%"


def _column_by_name(profile: FileProfile, name: str) -> ColumnProfile:
    for column in profile.columns:
        if column.name == name:
            return column
    raise DataLoadError(f"Field {name!r} is missing from {profile.name}")


def _top_tags_text(profile: FileProfile, limit: int = 5) -> str:
    if not profile.tags.top_tags:
        return "—"
    return ", ".join(
        f"{_safe_tag(tag)} ({count})" for tag, count in profile.tags.top_tags[:limit]
    )


def write_markdown_report(
    profiles: Sequence[FileProfile],
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the human-readable aggregate profile atomically."""
    differences = schema_differences(profiles)
    common = common_representation(profiles)
    lines = [
        "# Phase 02 source-file and tags profile (P02.2)",
        "",
        f"**Generated:** {generated_at or _utc_now()}  ",
        "**Scope:** Read-only profile of the five authorized Parquet files. "
        "No cleaning, identity resolution or temporal splitting was applied.  ",
        "**Source:** `data/raw/` (aggregate evidence only).",
        "",
        "## 1. File summary",
        "",
        "| File | Rows | Row groups | Fields | Tags type | Null tag rows | Empty lists | Non-empty | Distinct tags | Reconciled |",
        "|---|---:|---:|---:|---|---:|---:|---:|---:|---|",
    ]
    for profile in profiles:
        lines.append(
            f"| `{profile.name}` | {profile.rows:,} | {profile.row_groups} | "
            f"{len(profile.columns)} | `{_short_type(profile.tags.arrow_type)}` | "
            f"{profile.tags.null_rows:,} | {profile.tags.empty_list_rows:,} | "
            f"{profile.tags.non_empty_rows:,} | {profile.tags.distinct_tags:,} | "
            f"{'yes' if profile.reconciliation.matches else 'no'} |"
        )

    lines.extend(
        [
            "",
            "## 2. Row reconciliation",
            "",
            "| File | Footer rows | Row-group sum | Scanned tags rows | Matches |",
            "|---|---:|---:|---:|---|",
        ]
    )
    for profile in profiles:
        lines.append(
            f"| `{profile.name}` | {profile.reconciliation.footer_rows:,} | "
            f"{profile.reconciliation.row_group_sum:,} | "
            f"{profile.reconciliation.scanned_rows:,} | "
            f"{'yes' if profile.reconciliation.matches else 'no'} |"
        )

    lines.extend(
        [
            "",
            "## 3. Tags by year",
            "",
            "| Year | Rows | Null | Empty lists | Non-empty | Elements | Null elements | Distinct tags | Top tags |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for profile in profiles:
        year = re.search(r"(\d{4})", profile.name)
        label = year.group(1) if year else profile.name
        lines.append(
            f"| {label} | {profile.tags.rows:,} | {profile.tags.null_rows:,} | "
            f"{profile.tags.empty_list_rows:,} | {profile.tags.non_empty_rows:,} | "
            f"{profile.tags.element_count:,} | {profile.tags.null_element_count:,} | "
            f"{profile.tags.distinct_tags:,} | {_top_tags_text(profile)} |"
        )

    lines.extend(
        [
            "",
            "## 4. Schema differences and proposed common representation",
            "",
        ]
    )
    if differences:
        file_names = [profile.name for profile in profiles]
        header = "| Field | " + " | ".join(
            re.search(r"(\d{4})", name).group(1) if re.search(r"(\d{4})", name) else name
            for name in file_names
        ) + " | Proposed common type | Rationale |"
        lines.append(header)
        lines.append("|---|" + "---|" * len(file_names) + "---|---|")
        for difference in differences:
            cells = " | ".join(
                f"`{_short_type(difference.types_by_file.get(name, 'missing'))}`"
                for name in file_names
            )
            lines.append(
                f"| `{difference.field}` | {cells} | "
                f"`{_short_type(difference.proposed_common_type)}` | "
                f"{_md_escape(difference.rationale)} |"
            )
    else:
        lines.append("No Arrow type differences were found across the source files.")

    lines.extend(
        [
            "",
            "## 5. Null profile by field",
            "",
            "| Field | Common type | " + " | ".join(
                (re.search(r"(\d{4})", profile.name).group(1) if re.search(r"(\d{4})", profile.name) else profile.name)
                for profile in profiles
            ) + " | Method |",
            "|---|---|" + "---|" * len(profiles) + "---|",
        ]
    )
    for column in profiles[0].columns:
        cells = []
        methods = set()
        for profile in profiles:
            item = _column_by_name(profile, column.name)
            cells.append(_fraction(item.null_fraction))
            methods.add(item.method)
        method = ", ".join(sorted(methods))
        lines.append(
            f"| `{column.name}` | `{_short_type(common[column.name])}` | "
            + " | ".join(cells)
            + f" | {_md_escape(method)} |"
        )

    lines.extend(
        [
            "",
            "## 6. Common representation decision",
            "",
            "- `tags`: nullable `list<string>`. The 2022–2025 files are null-only at "
            "the logical level (physical INT32 with logical type `Null`); the 2026 "
            "file contains `list<string>` values. Preserve `null` versus `[]`; do not "
            "silently cast null to an empty list.",
            "- `recording_mbid` and `spotify_reference`: `large_string` for all years. "
            "The 2026 file already uses `large_string`; widening the earlier `string` "
            "columns is lossless.",
            "- All other fields keep their observed type; no lossy cast is proposed.",
            "- Null counts for scalar fields come from Parquet footer statistics. "
            "Nested list fields `artist_names` and `artist_mbids` are marked `n/a` "
            "because leaf statistics are not row-level; row-level profiling is "
            "deferred to P02.4/P02.5.",
            "- The `tags` values are an exact scan; top tags are aggregate and "
            "display-safe. No usernames or listener histories are included.",
            "",
            "## 7. Reproduce",
            "",
            "```bash",
            ".venv/bin/python scripts/audit_dataset.py",
            "```",
            "",
            "## 8. Limitations",
            "",
            "- This is a Phase 02 audit artifact; it does not clean, merge identities "
            "or create splits.",
            "- Top tags in this Markdown are capped at five per file; the JSON profile "
            "contains up to twenty.",
            "- Batch memory figures and full-scan timings are not part of this report; "
            "P02.6 and the completion report cover activity, popularity and sparsity.",
            "",
        ]
    )
    _write_atomic(path, "\n".join(lines))
