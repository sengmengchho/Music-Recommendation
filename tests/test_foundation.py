"""Foundation tests for Phase 01 (P01.8).

These tests verify paths, imports, configuration validation, the extracted-file
manifest, Parquet footer metadata, checksum consistency and the raw-data Git
safeguard. They do not inspect event values or train models.
"""

from __future__ import annotations

import copy
import hashlib
import importlib
import json
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from src.config import (
    ConfigError,
    PROJECT_ROOT,
    load_all_configs,
    resolve_path,
    validate_cross_config,
    validate_data_config,
    validate_evaluation_config,
    validate_models_config,
)

MANIFEST_PATH = PROJECT_ROOT / "reports" / "dataset_manifest.json"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
HASH_CHUNK_BYTES = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parquet_column(schema, path: str):
    """Return the Parquet column schema with the given dotted path."""
    for index in range(len(schema)):
        column = schema.column(index)
        if column.path == path:
            return column
    raise AssertionError(f"Missing Parquet column path: {path}")


@pytest.fixture(scope="module")
def configs() -> dict[str, dict]:
    return load_all_configs()


@pytest.fixture(scope="module")
def manifest() -> dict:
    assert MANIFEST_PATH.is_file(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def test_required_directories_exist() -> None:
    for relative in (
        "configs",
        "docs",
        "notebooks",
        "scripts",
        "app",
        "tests",
        "src",
        "artifacts",
        "reports",
        "data/raw",
        "data/interim",
        "data/processed",
        "data/quarantine",
    ):
        assert (PROJECT_ROOT / relative).is_dir(), f"Missing directory: {relative}"


def test_packages_import() -> None:
    for module_name in (
        "src",
        "src.data",
        "src.preprocessing",
        "src.features",
        "src.models",
        "src.evaluation",
        "src.serving",
        "src.config",
    ):
        assert importlib.import_module(module_name) is not None


def test_dependency_imports() -> None:
    for module_name in (
        "pandas",
        "pyarrow",
        "numpy",
        "scipy",
        "sklearn",
        "implicit",
        "matplotlib",
        "streamlit",
        "yaml",
        "joblib",
        "pytest",
        "jupyter_core",
    ):
        assert importlib.import_module(module_name) is not None
    als_module = importlib.import_module("implicit.als")
    assert hasattr(als_module, "AlternatingLeastSquares")


def test_python_and_environment() -> None:
    assert sys.version_info[:3] == (3, 12, 9), f"Expected CPython 3.12.9, got {sys.version}"
    assert platform.python_version() == "3.12.9"
    assert Path(sys.prefix).name == ".venv", f"Unexpected environment prefix: {sys.prefix}"


def test_configs_load_and_are_consistent(configs: dict[str, dict]) -> None:
    assert set(configs) == {"data", "models", "evaluation"}
    assert {name: config["seed"] for name, config in configs.items()} == {
        "data": 42,
        "models": 42,
        "evaluation": 42,
    }

    data = configs["data"]
    assert len(data["sources"]["expected_files"]) == 5
    assert data["sources"]["expected_total_rows"] == 8_095_075
    assert data["sources"]["expected_fields_per_file"] == 30
    assert sum(data["sources"]["expected_rows"].values()) == 8_095_075
    assert abs(
        data["split"]["train_fraction"]
        + data["split"]["validation_fraction"]
        + data["split"]["test_fraction"]
        - 1.0
    ) < 1e-9

    assert configs["evaluation"]["ranking"]["k_values"] == [5, 10, 20]
    assert configs["models"]["als"]["factors"] == 64
    assert data["split"]["strategy"] == "chronological"
    assert data["split"]["group_equal_timestamps"] is True
    assert configs["evaluation"]["split"]["test_scoring"] == "frozen"
    assert data["columns"]["genre"] == "genre"
    for field in configs["models"]["content"]["text_fields"]:
        assert field in data["columns"], f"Content feature not mapped: {field}"


def test_config_paths_resolve_under_project_root(configs: dict[str, dict]) -> None:
    for key in (
        "raw_dir",
        "interim_dir",
        "processed_dir",
        "quarantine_dir",
        "reports_dir",
        "manifest",
    ):
        resolved = resolve_path(configs["data"]["paths"][key])
        assert resolved.is_relative_to(PROJECT_ROOT), f"{key} resolved outside project: {resolved}"

    absolute = PROJECT_ROOT / "configs" / "data.yaml"
    assert resolve_path(absolute) == absolute


def test_data_config_rejects_bad_fraction(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["data"])
    broken["split"]["test_fraction"] = 0.05
    with pytest.raises(ConfigError, match="sum to 1.0"):
        validate_data_config(broken)


def test_data_config_rejects_random_split(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["data"])
    broken["split"]["strategy"] = "random"
    with pytest.raises(ConfigError, match="chronological"):
        validate_data_config(broken)


def test_data_config_rejects_missing_timestamp_grouping(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["data"])
    del broken["split"]["group_equal_timestamps"]
    with pytest.raises(ConfigError, match="group_equal_timestamps"):
        validate_data_config(broken)


def test_data_config_rejects_false_timestamp_grouping(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["data"])
    broken["split"]["group_equal_timestamps"] = False
    with pytest.raises(ConfigError, match="must be true"):
        validate_data_config(broken)


def test_evaluation_config_rejects_non_frozen_test_scoring(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["evaluation"])
    broken["split"]["test_scoring"] = "open"
    with pytest.raises(ConfigError, match="frozen"):
        validate_evaluation_config(broken)


def test_data_config_rejects_missing_seed(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["data"])
    del broken["seed"]
    with pytest.raises(ConfigError, match="seed"):
        validate_data_config(broken)


def test_data_config_rejects_bad_row_total(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["data"])
    broken["sources"]["expected_total_rows"] = 1
    with pytest.raises(ConfigError, match="expected_total_rows"):
        validate_data_config(broken)


def test_models_config_rejects_bad_weights(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["models"])
    broken["hybrid"]["weights"]["als"] = 0.1
    with pytest.raises(ConfigError, match="weights must sum to 1.0"):
        validate_models_config(broken)


def test_evaluation_config_rejects_unsorted_k(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["evaluation"])
    broken["ranking"]["k_values"] = [10, 5]
    with pytest.raises(ConfigError, match="strictly increasing"):
        validate_evaluation_config(broken)


def test_cross_config_rejects_unmapped_content_field(configs: dict[str, dict]) -> None:
    broken = copy.deepcopy(configs["models"])
    broken["content"]["text_fields"].append("not_a_dataset_field")
    with pytest.raises(ConfigError, match="not_a_dataset_field"):
        validate_cross_config(
            {
                "data": configs["data"],
                "models": broken,
                "evaluation": configs["evaluation"],
            }
        )


def test_manifest_header_and_checks(manifest: dict) -> None:
    assert manifest["manifest_version"] == "1.0"
    assert manifest["expected"]["file_count"] == 5
    assert manifest["expected"]["total_rows"] == 8_095_075
    assert manifest["expected"]["fields_per_file"] == 30
    assert manifest["totals"] == {
        "file_count": 5,
        "size_bytes": 276_198_349,
        "num_rows": 8_095_075,
    }
    assert manifest["all_checks_passed"] is True
    assert all(manifest["checks"].values()), manifest["checks"]


def test_manifest_lists_expected_files(manifest: dict, configs: dict[str, dict]) -> None:
    manifest_names = [entry["name"] for entry in manifest["files"]]
    expected_names = configs["data"]["sources"]["expected_files"]
    assert sorted(manifest_names) == sorted(expected_names)
    assert len(set(manifest_names)) == 5
    for entry in manifest["files"]:
        assert not Path(entry["relative_path"]).is_absolute()
        assert entry["num_columns"] == 30
        assert entry["num_rows"] == configs["data"]["sources"]["expected_rows"][entry["name"]]
        assert len(entry["sha256"]) == 64
        int(entry["sha256"], 16)
        assert entry["readability_check"]["status"] == "ok"


def test_data_raw_contains_exactly_five_authorized_files(
    manifest: dict, configs: dict[str, dict]
) -> None:
    expected = sorted(configs["data"]["sources"]["expected_files"])
    actual = sorted(path.name for path in RAW_DIR.iterdir())
    assert actual == expected, f"Unexpected data/raw contents: {actual}"
    assert set(entry["name"] for entry in manifest["files"]) == set(expected)


def test_manifest_schema_differences(manifest: dict) -> None:
    comparison = manifest["schema_comparison"]
    assert comparison["field_names_identical"] is True
    assert comparison["common_field_count"] == 30
    differences = {item["field"]: item for item in comparison["differences"]}
    assert {"tags", "recording_mbid", "spotify_reference"} <= set(differences)
    assert "list<element: string>" in differences["tags"]["types_by_type"]

    tags_2022 = next(entry for entry in manifest["files"] if entry["name"].startswith("listenbrainz_2022"))
    tags_2026 = next(entry for entry in manifest["files"] if entry["name"].startswith("listenbrainz_2026"))
    assert tags_2022["tags_arrow_type"] == "null"
    assert tags_2022["tags_parquet_columns"][0]["physical_type"] == "INT32"
    assert tags_2026["tags_arrow_type"] == "list<element: string>"
    assert tags_2026["tags_parquet_columns"][0]["path"] == "tags.list.element"


def test_live_parquet_schemas_match_manifest_claims(manifest: dict) -> None:
    manifest_files = {entry["name"]: entry for entry in manifest["files"]}
    assert len(manifest_files) == 5
    for name in sorted(manifest_files):
        year = int(name.split("_")[1])
        path = RAW_DIR / name
        arrow_schema = pq.read_schema(path)
        parquet_file = pq.ParquetFile(path)
        assert len(arrow_schema) == 30
        assert parquet_file.metadata.num_rows == manifest_files[name]["num_rows"]

        if year <= 2025:
            assert str(arrow_schema.field("tags").type) == "null"
            assert str(arrow_schema.field("recording_mbid").type) == "string"
            assert str(arrow_schema.field("spotify_reference").type) == "string"
            tags_column = parquet_column(parquet_file.schema, "tags")
            assert tags_column.physical_type == "INT32"
            assert str(tags_column.logical_type) == "Null"
        else:
            assert str(arrow_schema.field("tags").type) == "list<element: string>"
            assert str(arrow_schema.field("recording_mbid").type) == "large_string"
            assert str(arrow_schema.field("spotify_reference").type) == "large_string"
            tags_column = parquet_column(parquet_file.schema, "tags.list.element")
            assert tags_column.physical_type == "BYTE_ARRAY"
            assert str(tags_column.logical_type) == "String"

        assert str(arrow_schema.field("genre").type) == "large_string"


def test_manifest_declares_no_archive_dependency(manifest: dict) -> None:
    archive = manifest["source_baseline"]["archive"]
    assert archive["required"] is False
    assert archive["checked"] is False
    assert "not" in archive["note"].lower()


def test_data_zip_is_absent_and_not_required(manifest: dict) -> None:
    assert not (PROJECT_ROOT / "data.zip").exists()
    assert not (PROJECT_ROOT / "data" / "data.zip").exists()
    archive = manifest["source_baseline"]["archive"]
    assert archive["required"] is False
    assert archive["checked"] is False


def test_manifest_checksums_and_sizes(manifest: dict) -> None:
    total_size = 0
    for entry in manifest["files"]:
        path = PROJECT_ROOT / entry["relative_path"]
        assert path.is_file(), f"Missing raw file: {path}"
        assert path.stat().st_size == entry["size_bytes"]
        assert sha256_file(path) == entry["sha256"]
        total_size += entry["size_bytes"]
    assert total_size == manifest["totals"]["size_bytes"]


def test_parquet_footers_match_manifest(manifest: dict) -> None:
    for entry in manifest["files"]:
        path = PROJECT_ROOT / entry["relative_path"]
        parquet_file = pq.ParquetFile(path)
        assert parquet_file.metadata.num_rows == entry["num_rows"]
        assert parquet_file.metadata.num_columns == 30
        batch = next(parquet_file.iter_batches(batch_size=5))
        assert batch.num_rows > 0


def test_git_is_available() -> None:
    assert shutil.which("git") is not None, (
        "Git is required for the foundation checks; install Git and rerun the suite"
    )


def test_raw_parquet_files_are_not_git_tracked() -> None:
    completed = subprocess.run(
        ["git", "ls-files", "--", "data/raw"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    tracked = [line for line in completed.stdout.splitlines() if line.strip()]
    assert not any(line.endswith(".parquet") for line in tracked), tracked


def test_gitignore_covers_sensitive_paths(manifest: dict) -> None:
    paths = (
        ".venv/bin/python",
        manifest["files"][0]["relative_path"],
        "data.zip",
        "artifacts/probe",
    )
    for path in paths:
        completed = subprocess.run(
            ["git", "check-ignore", "-q", "--", path],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )
        assert completed.returncode == 0, f"{path} is not ignored by .gitignore"


def test_pip_check_reports_no_broken_requirements() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout
    assert "No broken requirements found." in completed.stdout


def test_reports_do_not_expose_host_paths_and_ledgers_do_not_expose_accounts() -> None:
    windows_absolute = re.compile(r"\b[A-Za-z]:\\[^\s`]+")
    wsl_mount = re.compile(r"/mnt/[a-z](?=[/\s`]|$)")
    linux_account = re.compile(r"(?<![\w`])/(?:home|root|Users)/[^/\s`]+")
    github_remote = re.compile(r"git@github\.com:[^/\s]+/")
    github_url = re.compile(r"https://github\.com/[^/\s]+/")

    report_patterns = (
        windows_absolute,
        wsl_mount,
        linux_account,
        github_remote,
        github_url,
    )
    ledger_patterns = (
        windows_absolute,
        linux_account,
        github_remote,
        github_url,
    )

    reports = sorted((PROJECT_ROOT / "reports").glob("*.md"))
    assert reports, "No Phase 01 markdown reports found"
    for report in reports:
        text = report.read_text(encoding="utf-8")
        for pattern in report_patterns:
            assert pattern.search(text) is None, (
                f"{report.relative_to(PROJECT_ROOT)} contains host/account data "
                f"matching {pattern.pattern!r}"
            )

    for path in (
        PROJECT_ROOT / "UPDATE.md",
        PROJECT_ROOT / "Tracking.md",
        PROJECT_ROOT / "README.md",
    ):
        text = path.read_text(encoding="utf-8")
        for pattern in ledger_patterns:
            assert pattern.search(text) is None, (
                f"{path.relative_to(PROJECT_ROOT)} contains account data "
                f"matching {pattern.pattern!r}"
            )


def test_setup_documentation_is_present() -> None:
    setup = (PROJECT_ROOT / "docs" / "environment_setup.md").read_text(encoding="utf-8")
    assert "Windows Smart App Control" in setup
    assert "uv python install 3.12.9" in setup
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "WSL" in readme
    assert "Windows PowerShell" not in readme
    assert "Ready for authorization" not in readme
    assert "await explicit owner authorization" not in readme
    assert "Phase 02 remains LOCKED" in readme
    assert "third independent audit" in readme
    tracking = (PROJECT_ROOT / "Tracking.md").read_text(encoding="utf-8")
    assert "P01.9 report is pending" not in tracking
    assert "| 1 | R-001 |" not in tracking
    agents = (PROJECT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "WSL Ubuntu" in agents


def test_dependency_files_are_present() -> None:
    pins = (
        "pandas==3.0.6",
        "pyarrow==26.0.1",
        "numpy==2.5.5",
        "scipy==1.18.1",
        "scikit-learn==1.9.1",
        "implicit==0.7.3",
        "matplotlib==3.11.2",
        "streamlit==1.68.0",
        "PyYAML==6.0.4",
        "joblib==1.6.0",
        "pytest==9.2.0",
        "jupyter==1.1.1",
    )
    requirements = (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8")
    lock = (PROJECT_ROOT / "requirements.lock").read_text(encoding="utf-8")
    for pin in pins:
        assert pin in requirements, f"Missing direct pin in requirements.txt: {pin}"
        assert pin in lock, f"Missing direct pin in requirements.lock: {pin}"
    pyproject = (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'requires-python = ">=3.12,<3.13"' in pyproject
