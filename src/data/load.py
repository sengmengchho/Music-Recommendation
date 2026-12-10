"""Bounded Parquet reading for the Phase 02 dataset audit (P02.1).

The audit is read-only. Every scan projects an explicit column list, reads
bounded ``RecordBatch`` objects and never rewrites the raw files. Row counts
come from the Parquet footer and are exact; distinct counts use the policy in
``configs/data.yaml`` so exact and approximate results are never mixed
silently.

Design details and the resource budget are recorded in
``docs/phase02_audit_design.md``.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from src.config import load_data_config, resolve_path

__all__ = [
    "AuditSettings",
    "CountPolicy",
    "DataLoadError",
    "FileMetadata",
    "SourceFile",
    "audit_settings",
    "count_rows",
    "estimate_batch_bytes",
    "iter_audit_batches",
    "iter_batches",
    "read_metadata",
    "resolve_source_files",
    "total_rows",
]

COUNT_MODES = ("auto", "exact", "approximate")


class DataLoadError(RuntimeError):
    """Raised when a source file cannot be read or an audit request is invalid."""


@dataclass(frozen=True)
class SourceFile:
    """One authorized raw Parquet file."""

    name: str
    path: Path


@dataclass(frozen=True)
class FileMetadata:
    """Footer metadata for one source file."""

    name: str
    rows: int
    row_groups: int
    columns: tuple[str, ...]
    schema: pa.Schema
    created_by: str | None


@dataclass(frozen=True)
class CountPolicy:
    """Exact/approximate distinct-count policy for the audit.

    ``auto`` uses exact counts for files at or below ``exact_max_rows`` and a
    deterministic sample above that threshold. ``exact`` and ``approximate``
    force one method for a documented reason.
    """

    mode: str
    exact_max_rows: int
    approximate_sample_rows: int
    sample_seed: int

    def __post_init__(self) -> None:
        if self.mode not in COUNT_MODES:
            raise ValueError(f"count mode must be one of {COUNT_MODES}, got {self.mode!r}")
        if self.exact_max_rows < 1:
            raise ValueError("exact_max_rows must be >= 1")
        if self.approximate_sample_rows < 1:
            raise ValueError("approximate_sample_rows must be >= 1")
        if self.sample_seed < 0:
            raise ValueError("sample_seed must be >= 0")

    def select(self, rows: int) -> str:
        """Return ``exact`` or ``approximate`` for a file with ``rows`` rows."""
        if rows < 0:
            raise ValueError("rows must be >= 0")
        if self.mode != "auto":
            return self.mode
        return "exact" if rows <= self.exact_max_rows else "approximate"


@dataclass(frozen=True)
class AuditSettings:
    """Validated audit settings derived from ``configs/data.yaml``."""

    batch_size: int
    projected_columns: tuple[str, ...]
    count_policy: CountPolicy
    max_batch_bytes: int
    io_threads: int
    assumed_string_bytes: int
    assumed_list_items: int

    def __post_init__(self) -> None:
        if self.batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        if not self.projected_columns:
            raise ValueError("projected_columns must not be empty")
        if len(set(self.projected_columns)) != len(self.projected_columns):
            raise ValueError("projected_columns must be unique")
        if self.max_batch_bytes < 1:
            raise ValueError("max_batch_bytes must be >= 1")
        if self.io_threads < 1:
            raise ValueError("io_threads must be >= 1")
        if self.assumed_string_bytes < 1:
            raise ValueError("assumed_string_bytes must be >= 1")
        if self.assumed_list_items < 1:
            raise ValueError("assumed_list_items must be >= 1")


def audit_settings(config: Mapping[str, Any] | None = None) -> AuditSettings:
    """Build validated audit settings from a data configuration mapping."""
    if config is None:
        config = load_data_config()
    audit = config["audit"]
    counts = audit["counts"]
    budget = audit["resource_budget"]
    return AuditSettings(
        batch_size=int(audit["batch_size"]),
        projected_columns=tuple(audit["projected_columns"]),
        count_policy=CountPolicy(
            mode=str(counts["mode"]),
            exact_max_rows=int(counts["exact_max_rows"]),
            approximate_sample_rows=int(counts["approximate_sample_rows"]),
            sample_seed=int(counts["sample_seed"]),
        ),
        max_batch_bytes=int(budget["max_batch_memory_mb"]) * 1024 * 1024,
        io_threads=int(budget["io_threads"]),
        assumed_string_bytes=int(budget["assumed_string_bytes"]),
        assumed_list_items=int(budget["assumed_list_items"]),
    )


def resolve_source_files(config: Mapping[str, Any]) -> tuple[SourceFile, ...]:
    """Resolve the configured source files and fail if any is missing."""
    raw_dir = resolve_path(config["paths"]["raw_dir"])
    sources = []
    for name in config["sources"]["expected_files"]:
        path = raw_dir / name
        if not path.is_file():
            raise DataLoadError(f"Missing expected source file: {path}")
        sources.append(SourceFile(name=name, path=path))
    if not sources:
        raise DataLoadError("No source files configured")
    return tuple(sources)


def _open_parquet(source: SourceFile) -> pq.ParquetFile:
    try:
        return pq.ParquetFile(source.path)
    except (OSError, pa.ArrowInvalid) as exc:
        raise DataLoadError(f"Cannot open Parquet file {source.path}: {exc}") from exc


def read_metadata(source: SourceFile) -> FileMetadata:
    """Read exact footer metadata without scanning event values."""
    parquet = _open_parquet(source)
    try:
        metadata = parquet.metadata
        return FileMetadata(
            name=source.name,
            rows=metadata.num_rows,
            row_groups=metadata.num_row_groups,
            columns=tuple(parquet.schema_arrow.names),
            schema=parquet.schema_arrow,
            created_by=metadata.created_by,
        )
    finally:
        parquet.close()


def _validate_columns(columns: Sequence[str], available: Sequence[str]) -> tuple[str, ...]:
    if isinstance(columns, (str, bytes)):
        raise DataLoadError("columns must be a sequence of names, not a single string")
    selected = tuple(columns)
    if not selected:
        raise DataLoadError("columns must not be empty")
    for name in selected:
        if not isinstance(name, str) or not name:
            raise DataLoadError("column names must be non-empty strings")
    if len(set(selected)) != len(selected):
        raise DataLoadError("columns must be unique")
    missing = [name for name in selected if name not in available]
    if missing:
        raise DataLoadError(
            f"Unknown columns: {missing}; available: {list(available)}"
        )
    return selected


def iter_batches(
    source: SourceFile,
    columns: Sequence[str] | None = None,
    *,
    batch_size: int = 50_000,
    row_groups: Sequence[int] | None = None,
    use_threads: bool = False,
) -> Iterator[pa.RecordBatch]:
    """Yield bounded record batches from one source file.

    ``columns`` is validated before reading. Passing ``None`` selects every
    top-level column; callers in the audit should always pass an explicit
    projection.
    """
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise DataLoadError("batch_size must be a positive integer")
    parquet = _open_parquet(source)
    try:
        available = tuple(parquet.schema_arrow.names)
        selected = available if columns is None else _validate_columns(columns, available)
        selected_groups: tuple[int, ...] | None = None
        if row_groups is not None:
            selected_groups = tuple(row_groups)
            if not selected_groups:
                raise DataLoadError("row_groups must not be empty")
            for index in selected_groups:
                if (
                    isinstance(index, bool)
                    or not isinstance(index, int)
                    or index < 0
                    or index >= parquet.metadata.num_row_groups
                ):
                    raise DataLoadError(
                        f"row group index {index!r} is outside 0.."
                        f"{parquet.metadata.num_row_groups - 1}"
                    )
        yield from parquet.iter_batches(
            batch_size=batch_size,
            row_groups=selected_groups,
            columns=list(selected),
            use_threads=use_threads,
        )
    finally:
        parquet.close()


def _type_bytes(dtype: pa.DataType, string_bytes: int, list_items: int) -> int:
    """Conservative per-value byte estimate for one Arrow type."""
    if pa.types.is_null(dtype):
        return 0
    if pa.types.is_boolean(dtype):
        return 1
    if pa.types.is_fixed_size_binary(dtype):
        return max(1, dtype.byte_width)
    if (
        pa.types.is_integer(dtype)
        or pa.types.is_floating(dtype)
        or pa.types.is_decimal(dtype)
        or pa.types.is_date(dtype)
        or pa.types.is_time(dtype)
        or pa.types.is_timestamp(dtype)
        or pa.types.is_duration(dtype)
        or pa.types.is_interval(dtype)
    ):
        return max(1, dtype.bit_width // 8)
    if (
        pa.types.is_string(dtype)
        or pa.types.is_large_string(dtype)
        or pa.types.is_binary(dtype)
        or pa.types.is_large_binary(dtype)
    ):
        return string_bytes
    if pa.types.is_fixed_size_list(dtype):
        return max(1, dtype.list_size) * _type_bytes(
            dtype.value_type, string_bytes, list_items
        )
    if pa.types.is_list(dtype) or pa.types.is_large_list(dtype):
        return list_items * _type_bytes(dtype.value_type, string_bytes, list_items)
    if pa.types.is_struct(dtype):
        return sum(_type_bytes(child.type, string_bytes, list_items) for child in dtype)
    if pa.types.is_map(dtype):
        return list_items * (
            _type_bytes(dtype.key_type, string_bytes, list_items)
            + _type_bytes(dtype.item_type, string_bytes, list_items)
        )
    if pa.types.is_dictionary(dtype):
        return max(4, _type_bytes(dtype.index_type, string_bytes, list_items)) + _type_bytes(
            dtype.value_type, string_bytes, list_items
        )
    # Unknown variable-width type: use the string assumption as a safe bound.
    return string_bytes


def estimate_batch_bytes(
    schema: pa.Schema,
    batch_size: int,
    *,
    assumed_string_bytes: int = 64,
    assumed_list_items: int = 8,
) -> int:
    """Estimate decoded bytes for one batch, including validity overhead."""
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    if assumed_string_bytes < 1 or assumed_list_items < 1:
        raise ValueError("string and list assumptions must be >= 1")
    per_row = sum(
        _type_bytes(field.type, assumed_string_bytes, assumed_list_items) + 1
        for field in schema
    )
    return per_row * batch_size


def iter_audit_batches(
    source: SourceFile,
    settings: AuditSettings,
    columns: Sequence[str] | None = None,
) -> Iterator[pa.RecordBatch]:
    """Yield audit batches after validating projection and memory budget.

    ``columns`` defaults to the configured event-level projection. A targeted
    audit may pass an explicit subset or superset; the same pre-flight memory
    budget is enforced for that projection.
    """
    metadata = read_metadata(source)
    selected = _validate_columns(
        settings.projected_columns if columns is None else columns,
        metadata.columns,
    )
    projected_schema = pa.schema(
        [metadata.schema.field(name) for name in selected]
    )
    estimate = estimate_batch_bytes(
        projected_schema,
        settings.batch_size,
        assumed_string_bytes=settings.assumed_string_bytes,
        assumed_list_items=settings.assumed_list_items,
    )
    if estimate > settings.max_batch_bytes:
        raise DataLoadError(
            f"Estimated batch for {source.name} is {estimate / 1024**2:.1f} MiB, "
            f"above the {settings.max_batch_bytes / 1024**2:.1f} MiB budget; "
            "reduce audit.batch_size or projected_columns"
        )
    yield from iter_batches(
        source,
        selected,
        batch_size=settings.batch_size,
        use_threads=settings.io_threads > 1,
    )


def count_rows(source: SourceFile) -> int:
    """Return the exact row count from the Parquet footer."""
    return read_metadata(source).rows


def total_rows(sources: Sequence[SourceFile]) -> int:
    """Return the exact footer row count across sources."""
    return sum(count_rows(source) for source in sources)
