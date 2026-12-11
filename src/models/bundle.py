"""Private model artifact paths pinned to approved feature inputs."""

from pathlib import Path
from time import monotonic
import resource

from src.config import CONFIG_DIR, load_yaml
from src.features.bundle import inputs
from src.preprocessing.clean import sha256
from src.preprocessing.contract import private_directory, write_json
from src.preprocessing.finalize import read_json


POLICY_FILE = CONFIG_DIR / "standalone.yaml"


def model_inputs():
    configs, _, features, _, validation = inputs()
    policy = load_yaml(POLICY_FILE)
    manifest_file = features / "manifest.json"
    digest = sha256(manifest_file)
    manifest = read_json(manifest_file)
    if (digest != policy["approved_feature_manifest_sha256"]
            or manifest["fit_split"] != "train" or manifest["test_scoring"] != "frozen"):
        raise ValueError("The approved training-only feature bundle changed")
    if any(sha256(CONFIG_DIR / name) != value for name, value in manifest["config_sha256"].items()):
        raise ValueError("Feature configuration differs from the frozen bundle")
    root = private_directory({"private_directory": str(features.parent / "models-v1")})
    return configs, policy, features, root, manifest, validation


def feature(features, manifest, stage, name) -> Path:
    if stage == "evaluation" and name not in ("validation_queries.parquet", "validation_relevance.parquet"):
        raise ValueError("Phase 05 can read validation evaluation rows only")
    path = features / stage / name
    if sha256(path) != manifest["files"][stage][name]:
        raise ValueError(f"Frozen feature fingerprint mismatch: {stage}/{name}")
    return path


def write_model_manifest(path, metadata, manifest, start):
    result = {
        "model_artifact_version": 1, "fit_split": "train", "selection_split": "validation",
        "test_scoring": "frozen",
        "feature_manifest_sha256": load_yaml(POLICY_FILE)["approved_feature_manifest_sha256"],
        "phase03_manifest_sha256": manifest["phase03_manifest_sha256"],
        "policy_sha256": sha256(POLICY_FILE),
        **metadata,
        "elapsed_seconds": round(monotonic() - start, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "files": {p.name: sha256(p) for p in sorted(path.iterdir()) if p.is_file()},
    }
    write_json(path / "manifest.json", result)
    return result


def verify_model(path, manifest, model):
    observed = read_json(path / "manifest.json")
    if (observed["model_artifact_version"] != 1 or observed["model"] != model
            or observed["feature_manifest_sha256"] != load_yaml(POLICY_FILE)["approved_feature_manifest_sha256"]
            or observed["phase03_manifest_sha256"] != manifest["phase03_manifest_sha256"]
            or observed["policy_sha256"] != sha256(POLICY_FILE)
            or observed["test_scoring"] != "frozen"
            or any(sha256(path / name) != value for name, value in observed["files"].items())):
        raise ValueError(f"Frozen model verification failed: {model}")
    return observed
