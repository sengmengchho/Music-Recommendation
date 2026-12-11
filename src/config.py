"""Configuration loading and validation for the project (P01.6).

The YAML files in ``configs/`` are the single source of runtime settings. This
module validates their shape and resolves relative paths against the repository
root so the project can move between machines without absolute paths.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "configs"
REQUIRED_CONFIG_FILES = ("data.yaml", "models.yaml", "evaluation.yaml")


class ConfigError(ValueError):
    """Raised when a project configuration file is missing or invalid."""


def _require_mapping(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{context} must be a mapping")
    return value


def _require_list(value: Any, context: str, *, min_length: int = 1) -> list[Any]:
    if not isinstance(value, list) or len(value) < min_length:
        raise ConfigError(f"{context} must be a list with at least {min_length} item(s)")
    return value


def _require_str(value: Any, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{context} must be a non-empty string")
    return value


def _require_int(value: Any, context: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{context} must be an integer")
    if minimum is not None and value < minimum:
        raise ConfigError(f"{context} must be >= {minimum}")
    return value


def _require_number(
    value: Any, context: str, *, minimum: float | None = None, maximum: float | None = None
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{context} must be a number")
    number = float(value)
    if minimum is not None and number < minimum:
        raise ConfigError(f"{context} must be >= {minimum}")
    if maximum is not None and number > maximum:
        raise ConfigError(f"{context} must be <= {maximum}")
    return number


def _require_bool(value: Any, context: str) -> bool:
    if not isinstance(value, bool):
        raise ConfigError(f"{context} must be a boolean")
    return value


def _get(mapping: dict[str, Any], key: str, context: str) -> Any:
    if key not in mapping:
        raise ConfigError(f"{context} is missing required key '{key}'")
    return mapping[key]


def load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML mapping from ``path`` with clear error messages."""
    if not path.is_file():
        raise ConfigError(f"Configuration file not found: {path}")
    try:
        parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {path}: {exc}") from exc
    return _require_mapping(parsed, str(path))


def resolve_path(value: str | Path) -> Path:
    """Resolve a configured path relative to the repository root."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()


def split_cutoff_seconds(config: dict[str, Any]) -> tuple[int, int]:
    """Read explicit, ordered UTC cutoffs at whole-second precision."""
    cutoffs = _require_mapping(config["split"]["cutoffs"], "data.split.cutoffs")
    seconds = []
    for name in ("validation_start_utc", "test_start_utc"):
        context = f"data.split.cutoffs.{name}"
        value = _require_str(_get(cutoffs, name, "data.split.cutoffs"), context)
        try:
            instant = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ConfigError(f"{context} must be an ISO 8601 UTC timestamp") from exc
        if instant.utcoffset() != timedelta(0) or instant.microsecond:
            raise ConfigError(f"{context} must explicitly use UTC at whole-second precision")
        seconds.append(int(instant.timestamp()))
    validation, test = seconds
    if validation >= test:
        raise ConfigError("data.split.cutoffs must put validation before test")
    return validation, test


def validate_data_config(config: dict[str, Any]) -> None:
    """Validate the shape and provisional values of ``data.yaml``."""
    _require_int(_get(config, "version", "data"), "data.version", minimum=1)
    _require_int(_get(config, "seed", "data"), "data.seed", minimum=0)

    paths = _require_mapping(_get(config, "paths", "data"), "data.paths")
    for key in (
        "raw_dir",
        "interim_dir",
        "processed_dir",
        "quarantine_dir",
        "reports_dir",
        "manifest",
    ):
        _require_str(_get(paths, key, "data.paths"), f"data.paths.{key}")
    for key in ("expected_files", "expected_rows", "expected_total_rows", "expected_fields_per_file"):
        _get(_require_mapping(_get(config, "sources", "data"), "data.sources"), key, "data.sources")

    sources = _require_mapping(_get(config, "sources", "data"), "data.sources")
    expected_files = _require_list(sources["expected_files"], "data.sources.expected_files")
    for index, name in enumerate(expected_files):
        _require_str(name, f"data.sources.expected_files[{index}]")
    if len(set(expected_files)) != len(expected_files):
        raise ConfigError("data.sources.expected_files contains duplicates")

    expected_rows = _require_mapping(sources["expected_rows"], "data.sources.expected_rows")
    if set(expected_rows) != set(expected_files):
        raise ConfigError("data.sources.expected_rows must use the same filenames as expected_files")
    for name, rows in expected_rows.items():
        _require_int(rows, f"data.sources.expected_rows.{name}", minimum=0)
    total_rows = _require_int(
        sources["expected_total_rows"], "data.sources.expected_total_rows", minimum=0
    )
    if sum(expected_rows.values()) != total_rows:
        raise ConfigError("data.sources.expected_total_rows does not equal the sum of expected_rows")
    _require_int(
        sources["expected_fields_per_file"],
        "data.sources.expected_fields_per_file",
        minimum=1,
    )

    columns = _require_mapping(_get(config, "columns", "data"), "data.columns")
    for key, value in columns.items():
        _require_str(value, f"data.columns.{key}")

    audit = _require_mapping(_get(config, "audit", "data"), "data.audit")
    _require_int(
        _get(audit, "batch_size", "data.audit"), "data.audit.batch_size", minimum=1
    )
    projected = _require_list(
        _get(audit, "projected_columns", "data.audit"), "data.audit.projected_columns"
    )
    declared_columns = set(columns.values())
    seen_columns: set[str] = set()
    for index, name in enumerate(projected):
        _require_str(name, f"data.audit.projected_columns[{index}]")
        if name in seen_columns:
            raise ConfigError("data.audit.projected_columns must be unique")
        if name not in declared_columns:
            raise ConfigError(
                f"data.audit.projected_columns entry '{name}' must be mapped in data.columns"
            )
        seen_columns.add(name)

    counts = _require_mapping(_get(audit, "counts", "data.audit"), "data.audit.counts")
    mode = _require_str(_get(counts, "mode", "data.audit.counts"), "data.audit.counts.mode")
    if mode not in {"auto", "exact", "approximate"}:
        raise ConfigError(
            "data.audit.counts.mode must be one of: auto, exact, approximate"
        )
    exact_max_rows = _require_int(
        _get(counts, "exact_max_rows", "data.audit.counts"),
        "data.audit.counts.exact_max_rows",
        minimum=1,
    )
    sample_rows = _require_int(
        _get(counts, "approximate_sample_rows", "data.audit.counts"),
        "data.audit.counts.approximate_sample_rows",
        minimum=1,
    )
    if sample_rows > exact_max_rows:
        raise ConfigError(
            "data.audit.counts.approximate_sample_rows must be <= exact_max_rows"
        )
    _require_int(
        _get(counts, "sample_seed", "data.audit.counts"),
        "data.audit.counts.sample_seed",
        minimum=0,
    )

    budget = _require_mapping(
        _get(audit, "resource_budget", "data.audit"), "data.audit.resource_budget"
    )
    _require_int(
        _get(budget, "max_batch_memory_mb", "data.audit.resource_budget"),
        "data.audit.resource_budget.max_batch_memory_mb",
        minimum=1,
    )
    _require_int(
        _get(budget, "io_threads", "data.audit.resource_budget"),
        "data.audit.resource_budget.io_threads",
        minimum=1,
    )
    _require_int(
        _get(budget, "assumed_string_bytes", "data.audit.resource_budget"),
        "data.audit.resource_budget.assumed_string_bytes",
        minimum=1,
    )
    _require_int(
        _get(budget, "assumed_list_items", "data.audit.resource_budget"),
        "data.audit.resource_budget.assumed_list_items",
        minimum=1,
    )

    processing = _require_mapping(_get(config, "processing", "data"), "data.processing")
    _require_int(_get(processing, "batch_size", "data.processing"), "data.processing.batch_size", minimum=1)
    _require_int(
        _get(processing, "hash_chunk_bytes", "data.processing"),
        "data.processing.hash_chunk_bytes",
        minimum=1,
    )
    _require_int(
        _get(processing, "max_workers", "data.processing"), "data.processing.max_workers", minimum=1
    )
    _require_bool(
        _get(processing, "low_memory", "data.processing"), "data.processing.low_memory"
    )

    split = _require_mapping(_get(config, "split", "data"), "data.split")
    strategy = _require_str(_get(split, "strategy", "data.split"), "data.split.strategy")
    if strategy != "chronological":
        raise ConfigError(
            "data.split.strategy must be 'chronological' for leakage-safe temporal evaluation"
        )
    group_equal_timestamps = _require_bool(
        _get(split, "group_equal_timestamps", "data.split"),
        "data.split.group_equal_timestamps",
    )
    if not group_equal_timestamps:
        raise ConfigError(
            "data.split.group_equal_timestamps must be true so equal timestamps stay in one split"
        )
    fractions = [
        _require_number(_get(split, key, "data.split"), f"data.split.{key}", minimum=0.0)
        for key in ("train_fraction", "validation_fraction", "test_fraction")
    ]
    if abs(sum(fractions) - 1.0) > 1e-9:
        raise ConfigError("data.split fractions must sum to 1.0")
    if "cutoffs" not in split:
        raise ConfigError("data.split is missing required key 'cutoffs'")
    if split["cutoffs"] is not None:
        split_cutoff_seconds(config)

    identity = _require_mapping(_get(config, "identity", "data"), "data.identity")
    _require_str(_get(identity, "mbid_field", "data.identity"), "data.identity.mbid_field")
    _require_str(_get(identity, "msid_field", "data.identity"), "data.identity.msid_field")
    _require_str(_get(identity, "fallback", "data.identity"), "data.identity.fallback")
    _require_bool(
        _get(identity, "allow_title_only_merge", "data.identity"),
        "data.identity.allow_title_only_merge",
    )


def validate_models_config(config: dict[str, Any]) -> None:
    """Validate the shape and provisional values of ``models.yaml``."""
    _require_int(_get(config, "version", "models"), "models.version", minimum=1)
    _require_int(_get(config, "seed", "models"), "models.seed", minimum=0)

    popularity = _require_mapping(_get(config, "popularity", "models"), "models.popularity")
    _require_str(_get(popularity, "score", "models.popularity"), "models.popularity.score")
    _require_int(
        _get(popularity, "min_listens", "models.popularity"),
        "models.popularity.min_listens",
        minimum=0,
    )

    content = _require_mapping(_get(config, "content", "models"), "models.content")
    text_fields = _require_list(
        _get(content, "text_fields", "models.content"), "models.content.text_fields"
    )
    for index, field in enumerate(text_fields):
        _require_str(field, f"models.content.text_fields[{index}]")
    _require_str(_get(content, "vectorizer", "models.content"), "models.content.vectorizer")
    _require_int(
        _get(content, "max_features", "models.content"),
        "models.content.max_features",
        minimum=1,
    )
    ngram_range = _require_list(
        _get(content, "ngram_range", "models.content"), "models.content.ngram_range"
    )
    if len(ngram_range) != 2:
        raise ConfigError("models.content.ngram_range must contain exactly two integers")
    start = _require_int(ngram_range[0], "models.content.ngram_range[0]", minimum=1)
    end = _require_int(ngram_range[1], "models.content.ngram_range[1]", minimum=1)
    if start > end:
        raise ConfigError("models.content.ngram_range must be ascending")
    _require_number(_get(content, "min_df", "models.content"), "models.content.min_df", minimum=0)
    _require_number(
        _get(content, "max_df", "models.content"),
        "models.content.max_df",
        minimum=0.0,
        maximum=1.0,
    )
    _require_str(_get(content, "similarity", "models.content"), "models.content.similarity")

    item_knn = _require_mapping(_get(config, "item_knn", "models"), "models.item_knn")
    _require_str(_get(item_knn, "similarity", "models.item_knn"), "models.item_knn.similarity")
    _require_int(
        _get(item_knn, "k_neighbors", "models.item_knn"),
        "models.item_knn.k_neighbors",
        minimum=1,
    )
    _require_number(
        _get(item_knn, "shrink", "models.item_knn"), "models.item_knn.shrink", minimum=0.0
    )

    als = _require_mapping(_get(config, "als", "models"), "models.als")
    _require_int(_get(als, "factors", "models.als"), "models.als.factors", minimum=1)
    _require_number(
        _get(als, "regularization", "models.als"), "models.als.regularization", minimum=0.0
    )
    _require_number(_get(als, "alpha", "models.als"), "models.als.alpha", minimum=0.0)
    _require_int(_get(als, "iterations", "models.als"), "models.als.iterations", minimum=1)
    _require_str(
        _get(als, "confidence_input", "models.als"), "models.als.confidence_input"
    )
    _require_str(_get(als, "confidence_note", "models.als"), "models.als.confidence_note")
    _require_bool(_get(als, "use_gpu", "models.als"), "models.als.use_gpu")
    _require_int(
        _get(als, "random_state", "models.als"), "models.als.random_state", minimum=0
    )

    hybrid = _require_mapping(_get(config, "hybrid", "models"), "models.hybrid")
    _require_bool(
        _get(hybrid, "normalize_scores", "models.hybrid"), "models.hybrid.normalize_scores"
    )
    _require_str(_get(hybrid, "fallback", "models.hybrid"), "models.hybrid.fallback")
    weights = _require_mapping(_get(hybrid, "weights", "models.hybrid"), "models.hybrid.weights")
    required_weights = {"popularity", "content", "item_knn", "als"}
    if set(weights) != required_weights:
        raise ConfigError(
            "models.hybrid.weights must contain exactly: " + ", ".join(sorted(required_weights))
        )
    weight_values = [
        _require_number(value, f"models.hybrid.weights.{name}", minimum=0.0)
        for name, value in weights.items()
    ]
    if abs(sum(weight_values) - 1.0) > 1e-9:
        raise ConfigError("models.hybrid.weights must sum to 1.0")


def validate_evaluation_config(config: dict[str, Any]) -> None:
    """Validate the shape and provisional values of ``evaluation.yaml``."""
    _require_int(_get(config, "version", "evaluation"), "evaluation.version", minimum=1)
    _require_int(_get(config, "seed", "evaluation"), "evaluation.seed", minimum=0)

    split = _require_mapping(_get(config, "split", "evaluation"), "evaluation.split")
    for key in ("train", "validation", "test", "test_scoring"):
        _require_str(_get(split, key, "evaluation.split"), f"evaluation.split.{key}")
    if split["test_scoring"] != "frozen":
        raise ConfigError(
            "evaluation.split.test_scoring must be 'frozen' until the Phase 06 freeze gate"
        )

    ranking = _require_mapping(_get(config, "ranking", "evaluation"), "evaluation.ranking")
    k_values = _require_list(_get(ranking, "k_values", "evaluation.ranking"), "evaluation.ranking.k_values")
    parsed_k = [
        _require_int(value, f"evaluation.ranking.k_values[{index}]", minimum=1)
        for index, value in enumerate(k_values)
    ]
    if parsed_k != sorted(set(parsed_k)):
        raise ConfigError("evaluation.ranking.k_values must be unique and strictly increasing")
    _require_str(
        _get(ranking, "primary_metric", "evaluation.ranking"), "evaluation.ranking.primary_metric"
    )
    metrics = _require_list(
        _get(ranking, "metrics", "evaluation.ranking"), "evaluation.ranking.metrics"
    )
    for index, metric in enumerate(metrics):
        _require_str(metric, f"evaluation.ranking.metrics[{index}]")
    _require_str(
        _get(ranking, "relevance", "evaluation.ranking"), "evaluation.ranking.relevance"
    )
    _require_bool(
        _get(ranking, "repeat_allowed", "evaluation.ranking"),
        "evaluation.ranking.repeat_allowed",
    )
    _require_bool(
        _get(ranking, "novel_item_discovery", "evaluation.ranking"),
        "evaluation.ranking.novel_item_discovery",
    )
    _require_str(
        _get(ranking, "candidate_policy", "evaluation.ranking"),
        "evaluation.ranking.candidate_policy",
    )
    _require_bool(
        _get(ranking, "exclude_history_for_discovery", "evaluation.ranking"),
        "evaluation.ranking.exclude_history_for_discovery",
    )

    cohorts = _require_mapping(_get(config, "cohorts", "evaluation"), "evaluation.cohorts")
    _require_bool(
        _get(cohorts, "warm_start", "evaluation.cohorts"), "evaluation.cohorts.warm_start"
    )
    _require_bool(
        _get(cohorts, "cold_start", "evaluation.cohorts"), "evaluation.cohorts.cold_start"
    )
    _require_int(
        _get(cohorts, "cold_start_min_interactions", "evaluation.cohorts"),
        "evaluation.cohorts.cold_start_min_interactions",
        minimum=0,
    )

    reporting = _require_mapping(_get(config, "reporting", "evaluation"), "evaluation.reporting")
    for key in ("report_coverage", "report_latency", "report_runtime"):
        _require_bool(
            _get(reporting, key, "evaluation.reporting"), f"evaluation.reporting.{key}"
        )


def validate_cross_config(configs: dict[str, dict[str, Any]]) -> None:
    """Validate relationships that span more than one configuration file."""
    data = configs["data"]
    models = configs["models"]
    evaluation = configs["evaluation"]

    data_columns = _require_mapping(data["columns"], "data.columns")
    for field in models["content"]["text_fields"]:
        if field not in data_columns:
            raise ConfigError(
                f"models.content.text_fields entry '{field}' must be mapped in data.columns"
            )

    seeds = {name: configs[name]["seed"] for name in ("data", "models", "evaluation")}
    if len(set(seeds.values())) != 1:
        raise ConfigError(f"data, models and evaluation seeds must match: {seeds}")


def load_config(name: str) -> dict[str, Any]:
    """Load and validate one named configuration file."""
    validators = {
        "data": validate_data_config,
        "models": validate_models_config,
        "evaluation": validate_evaluation_config,
    }
    if name not in validators:
        raise ConfigError(f"Unknown configuration: {name}")
    config = load_yaml(CONFIG_DIR / f"{name}.yaml")
    validators[name](config)
    return config


def load_data_config() -> dict[str, Any]:
    return load_config("data")


def load_models_config() -> dict[str, Any]:
    return load_config("models")


def load_evaluation_config() -> dict[str, Any]:
    return load_config("evaluation")


def load_all_configs() -> dict[str, dict[str, Any]]:
    """Load, validate and cross-check every project configuration file."""
    configs = {name: load_config(name) for name in ("data", "models", "evaluation")}
    validate_cross_config(configs)
    return configs
