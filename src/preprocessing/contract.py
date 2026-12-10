"""Versioned private output and row-accounting contract for Phase 03."""

from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import stat

import pyarrow as pa

from src.config import PROJECT_ROOT, load_yaml


VERSION = 1
CONFIG_PATH = PROJECT_ROOT / "configs" / "preprocessing.yaml"
LINEAGE = [
    pa.field("source_file", pa.string(), nullable=False),
    pa.field("source_row", pa.int64(), nullable=False),
]
REQUIRED_EVENT_FIELDS = [
    pa.field("user_id", pa.int64(), nullable=False),
    pa.field("timestamp", pa.int64(), nullable=False),
    pa.field("timestamp_utc", pa.timestamp("ms", "UTC"), nullable=False),
]
TEXT_FIELDS = (
    "recording_msid", "recording_mbid", "title", "artist", "album", "genre",
    "spotify_reference", "submission_client", "music_service", "album_source",
    "duration_source", "played_source", "submission_client_source", "music_service_source",
)
LIST_FIELDS = ("tags", "artist_names", "artist_mbids")
NUMBER_FIELDS = ("duration_ms", "played_ms")
FLAG_FIELDS = (
    "possible_duplicate_event", "album_conflict", "album_conflict_title_mismatch",
    "music_service_conflict", "timestamp_issue", "user_id_issue", "recording_id_issue",
)
EVENT_SCHEMA = pa.schema(
    LINEAGE + REQUIRED_EVENT_FIELDS
    + [pa.field(name, pa.large_string()) for name in TEXT_FIELDS]
    + [pa.field(name, pa.list_(pa.string())) for name in LIST_FIELDS]
    + [pa.field(name, pa.float64()) for name in NUMBER_FIELDS]
    + [pa.field(name, pa.bool_()) for name in FLAG_FIELDS],
    metadata={b"preprocessing_version": str(VERSION).encode()},
)
EXCLUSION_SCHEMA = pa.schema(
    LINEAGE + [pa.field("reason", pa.string(), nullable=False)],
    metadata=EVENT_SCHEMA.metadata,
)
SOURCE_COLUMNS = EVENT_SCHEMA.names[len(LINEAGE):]


class ExclusionReason(StrEnum):
    """Assign the first applicable row-level reason in validation order."""

    INVALID_TIMESTAMP = "invalid_timestamp"
    INVALID_USER = "invalid_user"
    INVALID_RECORDING = "invalid_recording"
    EXACT_DUPLICATE = "exact_duplicate"


def reconciled_counts(input_rows: int, retained: int, exclusions: Mapping[str, int]) -> dict:
    if any(key not in ExclusionReason for key in exclusions):
        raise ValueError("Unknown primary exclusion reason")
    if min(input_rows, retained, *exclusions.values()) < 0:
        raise ValueError("Negative row count")
    excluded = sum(exclusions.values())
    if retained + excluded != input_rows:
        raise ValueError("Input rows must equal retained plus excluded rows")
    return {
        "input": input_rows, "retained": retained, "excluded": excluded,
        "exclusions_by_reason": dict(sorted(exclusions.items())),
    }


def total_counts(files: Mapping[str, dict]) -> dict:
    exclusions = Counter()
    for counts in files.values():
        exclusions.update(counts["exclusions_by_reason"])
    return reconciled_counts(
        sum(counts["input"] for counts in files.values()),
        sum(counts["retained"] for counts in files.values()),
        exclusions,
    )


def load_preprocessing_config() -> dict:
    config = load_yaml(CONFIG_PATH)
    if config.get("version") != VERSION:
        raise ValueError("Unsupported preprocessing contract version")
    return config


def private_directory(config: Mapping) -> Path:
    path = Path(config["private_directory"]).expanduser().resolve()
    if path.is_relative_to(PROJECT_ROOT):
        raise ValueError("Private outputs require storage outside the repository")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise PermissionError("Private output directory must be owned by the current user with mode 0700")
    return path


@contextmanager
def atomic_run(output: Path) -> Iterator[Path]:
    """Publish a complete directory at once, and keep previously completed runs immutable."""
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Run already exists: {output.name}")
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as temp:
        staging = Path(temp) / "run"
        staging.mkdir(mode=0o700)
        yield staging
        staging.rename(output)


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
