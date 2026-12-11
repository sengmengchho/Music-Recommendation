"""Verify the approved Hybrid on validation and synthetic fixtures without test access."""

from importlib.metadata import version
import os
from pathlib import Path
import platform
import stat
import sys
from time import monotonic

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.select_deployment import deployment_record
from scripts.train_models import verify_selected
from src.evaluation.benchmark import Query, benchmark, validation_queries
from src.evaluation.hybrid_validation import PAYLOAD, SOURCES, build_fusion, live_ranker, load_sources
from src.evaluation.phase06_lock import LOCK_PATH
from src.models.verification import assert_same_ranking
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


DEPLOYMENT_SHA = "3aaaa923aa38c94ff1004ce6706695daf68fbcd4a130c3be1231a6cea7b6ca57"
DEPENDENCY_LOCK_SHA = "430a67c426a606fc2c08d5956513de7cc841d851dd4bd0010f662a13ea9a2d8c"
TEST_FILES = {"test.parquet", "test_queries.parquet", "test_relevance.parquet",
              "phase06_test_evaluation.json"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def guard_test_files(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if Path(os.fsdecode(args[0])).name in TEST_FILES:
            raise PermissionError("P06.7 validation and recommendation smoke must stay isolated from test")


def verify_environment():
    require(platform.python_version() == "3.12.9", "Expected the approved Python interpreter")
    lock = ROOT / "requirements.lock"
    require(sha256(lock) == DEPENDENCY_LOCK_SHA, "Dependency lock changed")
    pins = dict(line.split("==", 1) for line in lock.read_text().splitlines() if line.strip())
    require(all(version(name) == value for name, value in pins.items()), "Installed dependencies differ from lock")
    print(f"Python 3.12.9 and {len(pins)} dependency pins matched", flush=True)


def verify_deployment():
    parent, expected = deployment_record()
    bundle = parent / "deployment-v1"
    saved = bundle / "manifest.json"
    require(not parent.is_relative_to(ROOT), "Deployment storage must be outside the checkout")
    for path in (parent, bundle):
        require(not path.is_symlink() and path.is_dir() and path.stat().st_uid == os.getuid()
                and stat.S_IMODE(path.stat().st_mode) == 0o700, "Private directory protection changed")
    require(not saved.is_symlink() and saved.stat().st_uid == os.getuid()
            and stat.S_IMODE(saved.stat().st_mode) == 0o600, "Private manifest protection changed")
    require(sha256(saved) == DEPLOYMENT_SHA and read_json(saved) == expected,
            "Deployment manifest changed")
    require(expected["model"] == "hybrid", "Deployment candidate changed")
    for relative, digest in expected["dependency_sha256"].items():
        path = parent / relative
        require(path.resolve() == path and path.is_file() and path.stat().st_uid == os.getuid()
                and not path.stat().st_mode & 0o022, "Unprotected or redirected deployment dependency")
        require(sha256(path) == digest and path.stat().st_size == expected["dependency_bytes"][relative],
                "Deployment dependency differs from its recorded hash or size")
    print(f"Deployment manifest and {len(expected['dependency_sha256'])} referenced files verified", flush=True)
    return parent, expected


def smoke(rank, policy, ks):
    history = np.array([0, 1, 2], dtype=np.int64)
    warm = Query(0, history, frozenset(), frozenset(), 0)
    cold = Query(-1, history[:0], frozenset(), frozenset(), 0)
    size = len(policy.popularity_order)
    for query in (warm, cold):
        for mode in ("repeat_allowed", "novel"):
            results = {k: rank(query, mode, k) for k in ks}
            for k, result in results.items():
                items = result.items
                require(len(items) == len(np.unique(items)) == k and np.all((items >= 0) & (items < size)),
                        "Synthetic query returned invalid catalog recommendations")
                require(np.array_equal(items, results[max(ks)].items[:k]), "Top-K prefix differs")
                if mode == "novel":
                    require(not np.isin(items, query.history).any(), "Novel output contains an excluded item")
                if query is cold:
                    require(result.native_count == 0 and np.array_equal(items, policy.popularity_order[:k]),
                            "Unknown listener did not receive the frozen popularity fallback")
                else:
                    require(result.native_count > 0, "Warm fixture did not exercise native Hybrid scoring")
    print("Synthetic warm and unknown-listener ranks passed both protocols at K=5, 10, 20", flush=True)


def main():
    start = monotonic()
    sys.addaudithook(guard_test_files)
    verify_environment()
    parent, deployment = verify_deployment()
    lock = read_json(LOCK_PATH)
    features, models = parent / "features-v1", parent / "models-v1"
    manifest = read_json(features / "manifest.json")
    frozen = read_json(ROOT / "reports" / "phase03_validation.json")
    baseline = read_json(ROOT / "reports" / "phase05_model_comparison.json")
    hybrid = read_json(PAYLOAD)
    ks = lock["evaluation"]["k"]
    queries = validation_queries(features, manifest)
    require(len(queries) == baseline["validation_queries"], "Validation query count changed")
    with threadpool_limits(1, "blas"):
        reloaded = verify_selected(models, features, manifest, frozen, queries, ks)
        for name in SOURCES:
            assert_same_ranking(baseline["models"][name]["validation"],
                                reloaded["models"][name]["validation"])
        sources, policy = load_sources(models, features, manifest)
        config = deployment["configuration"]
        fusion, limit = build_fusion(config["parameters"], config["candidate_limit_per_source"])
        rank = live_ranker(fusion, limit, policy, sources)
        selected_metrics = benchmark(None, queries, policy, ks, rank_query=rank)
        assert_same_ranking(hybrid["selected_validation"], selected_metrics)
        smoke(rank, policy, ks)
    print("Five validation ranking hashes and full protocol aggregates matched", flush=True)
    print(f"Validation-only verification passed in {monotonic() - start:.2f}s", flush=True)


if __name__ == "__main__":
    main()
