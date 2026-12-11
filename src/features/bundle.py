"""Private feature artifact paths and frozen-input checks."""

from pathlib import Path
from time import monotonic
import resource

import pyarrow.parquet as pq

from src.config import PROJECT_ROOT, load_all_configs
from src.preprocessing.clean import sha256
from src.preprocessing.contract import load_preprocessing_config, private_directory, write_json
from src.preprocessing.finalize import OUTPUT, config_hashes, read_json


def inputs():
    configs = load_all_configs()
    parent = private_directory(load_preprocessing_config())
    frozen = parent / OUTPUT
    root = private_directory({"private_directory": str(parent / "features-v1")})
    validation = read_json(PROJECT_ROOT / "reports" / "phase03_validation.json")
    manifest = read_json(frozen / "manifest.json")
    if (
        validation["status"] != "verified"
        or sha256(frozen / "manifest.json") != validation["cutoff_manifest_sha256"]
        or manifest["config_sha256"] != config_hashes()
        or configs["evaluation"]["split"]["test_scoring"] != "frozen"
    ):
        raise ValueError("The approved Phase 03 bundle or frozen policy has changed")
    return configs, frozen, root, manifest, validation


def event_batches(frozen, manifest, split, columns, batch_size, *, verify=True):
    name = f"{split}.parquet"
    path = frozen / name
    if verify and sha256(path) != manifest["files"][name]["sha256"]:
        raise ValueError(f"Frozen hash mismatch: {name}")
    with pq.ParquetFile(path) as source:
        yield from source.iter_batches(batch_size=batch_size, columns=list(columns))


def write_stage(output: Path, stats: dict, start: float) -> dict:
    result = {
        "feature_version": 1,
        **stats,
        "files": {path.name: sha256(path) for path in sorted(output.iterdir()) if path.is_file()},
        "elapsed_seconds": round(monotonic() - start, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    write_json(output / "manifest.json", result)
    return result


def load_stage(root: Path, stage: str, frozen_sha256: str | None = None) -> dict:
    path = root / stage
    data = read_json(path / "manifest.json")
    if frozen_sha256 is not None and data.get("frozen_train_sha256") != frozen_sha256:
        raise ValueError(f"Feature stage does not match frozen training: {stage}")
    if any(sha256(path / name) != digest for name, digest in data["files"].items()):
        raise ValueError(f"Feature artifact fingerprint mismatch: {stage}")
    return data
