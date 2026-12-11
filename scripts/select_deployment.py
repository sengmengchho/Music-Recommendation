"""Select the Phase 06 deployment candidate from the owner-approved validation lock."""

import argparse
import math
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import load_yaml
from src.evaluation.hybrid_validation import BASELINE
from src.evaluation.phase06_lock import LOCK_PATH, build_evaluation_lock
from src.models.bundle import feature
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run, load_preprocessing_config, write_json
from src.preprocessing.finalize import read_json


APPROVED_LOCK = "f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472"
NAME = "deployment-v1"


def select(deployment, cpu_verified):
    """Apply the recorded order after resolving eligibility for each candidate."""
    order = deployment["tie_order"]
    scores = deployment["scores_frozen_for_p06_6"]
    if len(order) != len(set(order)) or set(order) != set(scores) or set(order) != set(cpu_verified):
        raise ValueError("Incomplete deployment evidence")
    if any(type(value) is not bool for value in cpu_verified.values()):
        raise ValueError("CPU eligibility is unresolved")
    eligible = [name for name in order if cpu_verified[name]]
    if not eligible:
        raise ValueError("No verified CPU models")
    keys = {}
    for name in eligible:
        ndcg = scores[name]["validation_repeat_ndcg_at_10"]
        p95 = scores[name]["validation_p95_ms_both_protocols"]
        if not math.isfinite(ndcg) or not math.isfinite(p95):
            raise ValueError("Incomplete validation metrics")
        keys[name] = (-ndcg, p95, order.index(name))
    return min(eligible, key=keys.__getitem__)


def deployment_record():
    if sha256(LOCK_PATH) != APPROVED_LOCK:
        raise ValueError("Evaluation lock differs from the owner-approved digest")
    lock = read_json(LOCK_PATH)
    if lock != build_evaluation_lock():
        raise ValueError("Frozen validation evidence or its lineage changed")
    baseline = read_json(BASELINE)
    config = load_yaml(ROOT / "configs" / "models.yaml")
    if baseline["status"] != "verified" or config["als"]["use_gpu"] is not False:
        raise ValueError("Frozen CPU validation evidence is unresolved")
    # The locked Phase 05 CPU comparison and Phase 06 live CPU replay establish eligibility.
    # The project defines no latency cap. The frozen p95 is a tiebreaker.
    cpu_verified = dict.fromkeys(lock["deployment"]["tie_order"], True)
    selected = select(lock["deployment"], cpu_verified)
    parent = Path(load_preprocessing_config()["private_directory"]).expanduser().resolve()
    features = parent / "features-v1"
    feature_manifest = read_json(features / "manifest.json")
    sources = lock["hybrid_configuration"]["component_order"] if selected == "hybrid" else [selected]
    model_dependencies = dict.fromkeys([*sources, "popularity"])
    files = {}
    for name in model_dependencies:
        prefix = f"models-v1/{name}"
        path = parent / prefix / "manifest.json"
        model = read_json(path)
        payload = lock["standalone_payload_sha256"][name]
        if model["files"] != payload:
            raise ValueError(f"Model payload hashes differ from the lock: {name}")
        files[f"{prefix}/manifest.json"] = lock["standalone_manifests_sha256"][name]
        files.update({f"{prefix}/{filename}": digest for filename, digest in payload.items()})
    files["features-v1/manifest.json"] = lock["upstream_sha256"]["phase04_feature_manifest"]
    files["models-v1/manifest.json"] = lock["upstream_sha256"]["phase05_model_manifest"]
    runtime_features = [("interactions", "play_counts.npz")]
    if "content_based" in sources:
        runtime_features.append(("content", "item_features.npz"))
    if "item_knn" in sources:
        runtime_features.append(("weights", "log1p_play_counts.npz"))
    for stage, filename in runtime_features:
        feature(features, feature_manifest, stage, filename)
        files[f"features-v1/{stage}/{filename}"] = feature_manifest["files"][stage][filename]
    if selected == "hybrid":
        files["hybrid-v1/manifest.json"] = lock["upstream_sha256"]["hybrid_private_manifest"]
    return parent, {
        "version": 1,
        "task": "P06.6",
        "status": "candidate_pending_owner_approval",
        "model": selected,
        "configuration": (lock["hybrid_configuration"] if selected == "hybrid"
                          else lock["standalone_configuration"][selected]),
        "fallback": "frozen_popularity",
        "evaluation_lock_sha256": APPROVED_LOCK,
        "source_sha256": lock["source_sha256"],
        "config_sha256": lock["config_sha256"],
        "selection_split": "validation",
        "selection": lock["deployment"],
        "cpu_verified": cpu_verified,
        "dependency_paths_relative_to": "bundle_parent",
        "dependency_sha256": files,
        "dependency_bytes": {name: (parent / name).stat().st_size for name in files},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verify the existing private bundle")
    args = parser.parse_args()
    parent, expected = deployment_record()
    bundle = parent / NAME
    manifest = bundle / "manifest.json"
    if not args.verify:
        with atomic_run(bundle) as staging:
            target = staging / manifest.name
            target.touch(mode=0o600, exist_ok=False)
            write_json(target, expected)
    for path, mode in ((bundle, 0o700), (manifest, 0o600)):
        if path.is_symlink() or path.stat().st_uid != os.getuid() or stat.S_IMODE(path.stat().st_mode) != mode:
            raise PermissionError("Deployment evidence must be private to its WSL owner")
    if read_json(manifest) != expected:
        raise ValueError("Deployment bundle differs from frozen validation evidence")
    print(f"{NAME}: {expected['model']}")
    print("Deployment manifest SHA-256:", sha256(manifest))
    print("Selection and dependency verification passed (validation only).")


if __name__ == "__main__":
    main()
