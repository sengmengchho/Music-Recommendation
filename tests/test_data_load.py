"""Fixture tests for the bounded Parquet reader and audit policy (P02.1).

The fixtures are tiny synthetic Parquet files written under ``tmp_path``. They
exercise batching, projection, row-group selection, metadata, the memory
budget and configuration validation without reading the full raw dataset.
"""

from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.config import ConfigError, load_data_config, validate_data_config
from src.data.load import (
    AuditSettings,
    CountPolicy,
    DataLoadError,
    SourceFile,
    audit_settings,
    count_rows,
    estimate_batch_bytes,
    iter_audit_batches,
    iter_batches,
    read_metadata,
    resolve_source_files,
    total_rows,
)


@pytest.fixture()
def sample_source(tmp_path: Path) -> SourceFile:
    table = pa.table(
        {
            "user_id": ["u1", "u2", "u3", "u4", "u5"],
            "recording_mbid": ["m1", "m2", None, "m4", "m5"],
            "timestamp": pa.array([10, 20, 30, 40, 50], type=pa.int64()),
            "tags": pa.array(
                [["rock"], [], None, ["pop", "jazz"], ["rock"]],
                type=pa.list_(pa.string()),
            ),
            "extra": [1, 2, 3, 4, 5],
        }
    )
    path = tmp_path / "sample.parquet"
    pq.write_table(table, path, row_group_size=2)
    return SourceFile(name="sample.parquet", path=path)


@pytest.fixture(scope="module")
def data_config() -> dict:
    return load_data_config()


def test_read_metadata_reports_footer_shape(sample_source: SourceFile) -> None:
    metadata = read_metadata(sample_source)
    assert metadata.name == "sample.parquet"
    assert metadata.rows == 5
    assert metadata.row_groups == 3
    assert metadata.columns == (
        "user_id",
        "recording_mbid",
        "timestamp",
        "tags",
        "extra",
    )
    assert metadata.schema.field("tags").type == pa.list_(pa.string())
    assert metadata.created_by


def test_iter_batches_respects_batch_size_and_projection(sample_source: SourceFile) -> None:
    batches = list(
        iter_batches(sample_source, ["user_id", "tags"], batch_size=2)
    )
    assert [batch.num_rows for batch in batches] == [2, 2, 1]
    assert all(batch.schema.names == ["user_id", "tags"] for batch in batches)
    assert [value for batch in batches for value in batch["user_id"].to_pylist()] == [
        "u1",
        "u2",
        "u3",
        "u4",
        "u5",
    ]


def test_iter_batches_selects_row_groups(sample_source: SourceFile) -> None:
    batches = list(
        iter_batches(sample_source, ["user_id"], batch_size=10, row_groups=[1])
    )
    assert sum(batch.num_rows for batch in batches) == 2
    assert [value for batch in batches for value in batch["user_id"].to_pylist()] == [
        "u3",
        "u4",
    ]


@pytest.mark.parametrize("batch_size", [0, -1, True, 1.5])
def test_iter_batches_rejects_invalid_batch_size(
    sample_source: SourceFile, batch_size: object
) -> None:
    with pytest.raises(DataLoadError, match="batch_size"):
        list(iter_batches(sample_source, ["user_id"], batch_size=batch_size))  # type: ignore[arg-type]


def test_iter_batches_rejects_unknown_column(sample_source: SourceFile) -> None:
    with pytest.raises(DataLoadError, match="Unknown columns"):
        list(iter_batches(sample_source, ["missing"], batch_size=2))


def test_iter_batches_rejects_duplicate_or_empty_projection(
    sample_source: SourceFile,
) -> None:
    with pytest.raises(DataLoadError, match="unique"):
        list(iter_batches(sample_source, ["user_id", "user_id"], batch_size=2))
    with pytest.raises(DataLoadError, match="empty"):
        list(iter_batches(sample_source, [], batch_size=2))


def test_iter_batches_rejects_single_string_projection(sample_source: SourceFile) -> None:
    with pytest.raises(DataLoadError, match="sequence"):
        list(iter_batches(sample_source, "user_id", batch_size=2))  # type: ignore[arg-type]


def test_iter_batches_rejects_out_of_range_row_group(sample_source: SourceFile) -> None:
    with pytest.raises(DataLoadError, match="row group index"):
        list(iter_batches(sample_source, ["user_id"], batch_size=2, row_groups=[99]))


def test_count_rows_uses_exact_footer_count(sample_source: SourceFile) -> None:
    assert count_rows(sample_source) == 5
    assert total_rows([sample_source]) == 5


def test_estimate_batch_bytes_handles_common_types() -> None:
    schema = pa.schema(
        [
            pa.field("i", pa.int64()),
            pa.field("b", pa.bool_()),
            pa.field("s", pa.string()),
            pa.field("tags", pa.list_(pa.string())),
            pa.field("n", pa.null()),
        ]
    )
    expected_per_row = (8 + 1) + (1 + 1) + (64 + 1) + (8 * 64 + 1) + (0 + 1)
    assert estimate_batch_bytes(schema, 10) == expected_per_row * 10


def test_audit_settings_match_config(data_config: dict) -> None:
    settings = audit_settings(data_config)
    assert settings.batch_size == 100_000
    assert len(settings.projected_columns) == 10
    assert settings.projected_columns[0] == "user_id"
    assert settings.count_policy.mode == "auto"
    assert settings.count_policy.exact_max_rows == 2_000_000
    assert settings.count_policy.approximate_sample_rows == 1_000_000
    assert settings.count_policy.sample_seed == 42
    assert settings.max_batch_bytes == 256 * 1024 * 1024
    assert settings.io_threads == 1


def test_count_policy_selects_method() -> None:
    policy = CountPolicy(
        mode="auto",
        exact_max_rows=10,
        approximate_sample_rows=5,
        sample_seed=42,
    )
    assert policy.select(0) == "exact"
    assert policy.select(10) == "exact"
    assert policy.select(11) == "approximate"

    forced_exact = CountPolicy(
        mode="exact",
        exact_max_rows=10,
        approximate_sample_rows=5,
        sample_seed=42,
    )
    assert forced_exact.select(1_000) == "exact"

    forced_approx = CountPolicy(
        mode="approximate",
        exact_max_rows=10,
        approximate_sample_rows=5,
        sample_seed=42,
    )
    assert forced_approx.select(1) == "approximate"

    with pytest.raises(ValueError, match="rows must be"):
        policy.select(-1)
    with pytest.raises(ValueError, match="count mode"):
        CountPolicy(
            mode="sampled",
            exact_max_rows=10,
            approximate_sample_rows=5,
            sample_seed=42,
        )


def _audit_settings() -> AuditSettings:
    return AuditSettings(
        batch_size=2,
        projected_columns=("user_id", "tags"),
        count_policy=CountPolicy(
            mode="auto",
            exact_max_rows=10,
            approximate_sample_rows=5,
            sample_seed=42,
        ),
        max_batch_bytes=10 * 1024 * 1024,
        io_threads=1,
        assumed_string_bytes=64,
        assumed_list_items=8,
    )


def test_iter_audit_batches_uses_projection_and_budget(sample_source: SourceFile) -> None:
    settings = _audit_settings()
    batches = list(iter_audit_batches(sample_source, settings))
    assert [batch.num_rows for batch in batches] == [2, 2, 1]
    assert all(batch.schema.names == ["user_id", "tags"] for batch in batches)


def test_iter_audit_batches_accepts_targeted_projection(
    sample_source: SourceFile,
) -> None:
    settings = _audit_settings()
    batches = list(
        iter_audit_batches(
            sample_source,
            settings,
            ("user_id", "recording_mbid"),
        )
    )
    assert [batch.num_rows for batch in batches] == [2, 2, 1]
    assert all(
        batch.schema.names == ["user_id", "recording_mbid"] for batch in batches
    )


def test_iter_audit_batches_rejects_projection_above_budget(
    sample_source: SourceFile,
) -> None:
    settings = replace(_audit_settings(), max_batch_bytes=1)
    with pytest.raises(DataLoadError, match="budget"):
        list(iter_audit_batches(sample_source, settings))


def test_iter_audit_batches_rejects_unknown_projected_column(
    sample_source: SourceFile,
) -> None:
    settings = replace(
        _audit_settings(),
        projected_columns=("user_id", "missing"),
    )
    with pytest.raises(DataLoadError, match="Unknown columns"):
        list(iter_audit_batches(sample_source, settings))


def test_resolve_source_files_uses_configured_order(tmp_path: Path) -> None:
    config = copy.deepcopy(load_data_config())
    config["paths"]["raw_dir"] = str(tmp_path)
    for name in config["sources"]["expected_files"]:
        (tmp_path / name).write_bytes(b"")
    sources = resolve_source_files(config)
    assert [source.name for source in sources] == config["sources"]["expected_files"]
    assert all(source.path.parent == tmp_path for source in sources)


def test_resolve_source_files_rejects_missing_file(tmp_path: Path) -> None:
    config = copy.deepcopy(load_data_config())
    config["paths"]["raw_dir"] = str(tmp_path)
    with pytest.raises(DataLoadError, match="Missing expected source file"):
        resolve_source_files(config)


def test_data_config_rejects_unknown_audit_column(data_config: dict) -> None:
    broken = copy.deepcopy(data_config)
    broken["audit"]["projected_columns"].append("not_a_column")
    with pytest.raises(ConfigError, match="not_a_column"):
        validate_data_config(broken)


def test_data_config_rejects_duplicate_audit_column(data_config: dict) -> None:
    broken = copy.deepcopy(data_config)
    broken["audit"]["projected_columns"].append("user_id")
    with pytest.raises(ConfigError, match="unique"):
        validate_data_config(broken)


def test_data_config_rejects_bad_count_mode(data_config: dict) -> None:
    broken = copy.deepcopy(data_config)
    broken["audit"]["counts"]["mode"] = "sampled"
    with pytest.raises(ConfigError, match="counts.mode"):
        validate_data_config(broken)


def test_data_config_rejects_bad_resource_budget(data_config: dict) -> None:
    broken = copy.deepcopy(data_config)
    broken["audit"]["resource_budget"]["max_batch_memory_mb"] = 0
    with pytest.raises(ConfigError, match="max_batch_memory_mb"):
        validate_data_config(broken)


def test_data_config_rejects_sample_larger_than_exact_threshold(data_config: dict) -> None:
    broken = copy.deepcopy(data_config)
    broken["audit"]["counts"]["approximate_sample_rows"] = 3_000_000
    with pytest.raises(ConfigError, match="must be <="):
        validate_data_config(broken)
