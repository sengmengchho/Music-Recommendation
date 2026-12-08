"""Generate the authorized extracted-Parquet dataset manifest (P01.5).

Reads only Parquet footers and a tiny first batch per file. It never loads a
full dataset, never prints raw event values and never modifies ``data/raw``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

EXPECTED_ROWS = {
    "listenbrainz_2022_prepared.parquet": 1_060_932,
    "listenbrainz_2023_prepared.parquet": 1_260_390,
    "listenbrainz_2024_prepared.parquet": 1_461_927,
    "listenbrainz_2025_prepared.parquet": 1_500_880,
    "listenbrainz_2026_prepared.parquet": 2_810_946,
}
EXPECTED_TOTAL_ROWS = 8_095_075
EXPECTED_FIELDS = 30
HASH_CHUNK_BYTES = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def arrow_schema_fields(schema: pa.Schema) -> list[dict[str, Any]]:
    return [
        {
            "name": field.name,
            "type": str(field.type),
            "nullable": bool(field.nullable),
        }
        for field in schema
    ]


def parquet_tags_columns(parquet_file: pq.ParquetFile) -> list[dict[str, str]]:
    """Return every Parquet leaf under the top-level ``tags`` field."""
    matches: list[dict[str, str]] = []
    schema = parquet_file.schema
    for index in range(len(schema)):
        column = schema.column(index)
        path = str(column.path)
        if path == "tags" or path.startswith("tags."):
            matches.append(
                {
                    "path": path,
                    "physical_type": str(column.physical_type),
                    "logical_type": str(column.logical_type),
                    "converted_type": str(column.converted_type),
                }
            )
    return matches


def compression_types(parquet_file: pq.ParquetFile) -> list[str]:
    found: set[str] = set()
    metadata = parquet_file.metadata
    for row_group in range(metadata.num_row_groups):
        group = metadata.row_group(row_group)
        for column in range(group.num_columns):
            found.add(str(group.column(column).compression))
    return sorted(found)


def read_first_batch(parquet_file: pq.ParquetFile, batch_size: int = 5) -> int:
    """Read a tiny batch to prove the file is readable, without keeping values."""
    if parquet_file.metadata.num_rows == 0:
        return 0
    batch = next(parquet_file.iter_batches(batch_size=batch_size))
    return int(batch.num_rows)


def build_manifest(data_dir: Path, repo_root: Path) -> dict[str, Any]:
    files = sorted(data_dir.glob("listenbrainz_*_prepared.parquet"))
    if len(files) != len(EXPECTED_ROWS):
        raise ValueError(
            f"Expected {len(EXPECTED_ROWS)} prepared Parquet files, found {len(files)}"
        )

    actual_names = {path.name for path in files}
    unexpected = sorted(actual_names - set(EXPECTED_ROWS))
    missing = sorted(set(EXPECTED_ROWS) - actual_names)
    if unexpected or missing:
        raise ValueError(f"Unexpected files: {unexpected}; missing files: {missing}")

    entries: list[dict[str, Any]] = []
    schema_types: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    for path in files:
        parquet_file = pq.ParquetFile(path)
        metadata = parquet_file.metadata
        arrow_fields = arrow_schema_fields(parquet_file.schema_arrow)
        field_names = [field["name"] for field in arrow_fields]

        for field in arrow_fields:
            schema_types[field["name"]][field["type"]].append(path.name)

        entry = {
            "name": path.name,
            "relative_path": path.relative_to(repo_root).as_posix(),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "num_rows": int(metadata.num_rows),
            "num_columns": int(metadata.num_columns),
            "num_row_groups": int(metadata.num_row_groups),
            "format_version": str(metadata.format_version),
            "created_by": str(metadata.created_by),
            "compression": compression_types(parquet_file),
            "schema_arrow": arrow_fields,
            "parquet_schema_text": str(parquet_file.schema),
            "tags_arrow_type": next(
                field["type"] for field in arrow_fields if field["name"] == "tags"
            ),
            "tags_parquet_columns": parquet_tags_columns(parquet_file),
            "readability_check": {
                "first_batch_rows": read_first_batch(parquet_file),
                "status": "ok",
            },
        }
        entry["expected_rows"] = EXPECTED_ROWS[path.name]
        entry["rows_match_expected"] = entry["num_rows"] == entry["expected_rows"]
        entry["fields_match_expected"] = entry["num_columns"] == EXPECTED_FIELDS
        entries.append(entry)

    total_rows = sum(entry["num_rows"] for entry in entries)
    total_size = sum(entry["size_bytes"] for entry in entries)
    field_name_sets = {tuple(field["name"] for field in entry["schema_arrow"]) for entry in entries}
    field_names_identical = len(field_name_sets) == 1

    differences = []
    for field_name, types in sorted(schema_types.items()):
        if len(types) > 1:
            differences.append(
                {
                    "field": field_name,
                    "types_by_file": {
                        file_name: type_name
                        for type_name, file_names in sorted(types.items())
                        for file_name in file_names
                    },
                    "types_by_type": {
                        type_name: sorted(file_names)
                        for type_name, file_names in sorted(types.items())
                    },
                }
            )

    checks = {
        "file_count_matches": len(entries) == len(EXPECTED_ROWS),
        "all_expected_names_present": not missing and not unexpected,
        "all_row_counts_match": all(entry["rows_match_expected"] for entry in entries),
        "total_rows_match": total_rows == EXPECTED_TOTAL_ROWS,
        "all_field_counts_match": all(entry["fields_match_expected"] for entry in entries),
        "field_names_identical_across_files": field_names_identical,
        "all_sha256_recorded": all(
            len(entry["sha256"]) == 64 for entry in entries
        ),
        "all_files_readable": all(
            entry["readability_check"]["status"] == "ok" for entry in entries
        ),
        "known_tags_difference_documented": any(
            difference["field"] == "tags" for difference in differences
        ),
    }

    return {
        "manifest_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_baseline": {
            "description": (
                "Five owner-authorized prepared ListenBrainz Parquet files extracted "
                "in data/raw/; count baseline confirmed 2026-12-06."
            ),
            "archive": {
                "required": False,
                "checked": False,
                "note": (
                    "data.zip is not part of the authorized baseline and was not "
                    "recreated, downloaded or hashed."
                ),
            },
        },
        "expected": {
            "file_count": len(EXPECTED_ROWS),
            "total_rows": EXPECTED_TOTAL_ROWS,
            "fields_per_file": EXPECTED_FIELDS,
            "rows_by_file": dict(sorted(EXPECTED_ROWS.items())),
        },
        "files": entries,
        "totals": {
            "file_count": len(entries),
            "size_bytes": total_size,
            "num_rows": total_rows,
        },
        "schema_comparison": {
            "field_names_identical": field_names_identical,
            "common_field_count": (
                len(next(iter(field_name_sets))) if len(field_name_sets) == 1 else None
            ),
            "differences": differences,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "tool_versions": {
            "python": platform.python_version(),
            "pyarrow": pa.__version__,
            "platform": platform.platform(),
        },
        "privacy_note": (
            "Only file metadata, schema information, counts and hashes are recorded; "
            "no event values, usernames or listening histories are included."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Directory containing the five prepared Parquet files (default: data/raw).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Manifest output path (default: reports/dataset_manifest.json).",
    )
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parents[1]
    data_dir = (args.data_dir or repo_root / "data" / "raw").resolve()
    output = (args.output or repo_root / "reports" / "dataset_manifest.json").resolve()

    manifest = build_manifest(data_dir, repo_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    temporary.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, output)

    print(f"Wrote {output}")
    print(f"Files: {manifest['totals']['file_count']}, rows: {manifest['totals']['num_rows']:,}")
    print(f"All checks passed: {manifest['all_checks_passed']}")
    for difference in manifest["schema_comparison"]["differences"]:
        print(f"Schema difference: {difference['field']} -> {difference['types_by_type']}")
    return 0 if manifest["all_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
