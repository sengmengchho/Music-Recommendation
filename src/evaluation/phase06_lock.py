"""Build a pre-test lock from frozen manifests, with no test payload reader."""

from src.config import PROJECT_ROOT
from src.evaluation.hybrid_validation import BASELINE, HYBRID_CONFIG, PAYLOAD, approved_inputs
from src.models.hybrid import SOURCES
from src.preprocessing.clean import sha256
from src.preprocessing.contract import CONFIG_PATH, load_preprocessing_config
from src.preprocessing.finalize import read_json


LOCK_PATH = PROJECT_ROOT / "reports" / "phase06_evaluation_lock.json"
PROTOCOL_SOURCES = (
    "src/evaluation/benchmark.py", "src/evaluation/metrics.py", "src/evaluation/hybrid_validation.py",
    "src/evaluation/phase06_lock.py", "src/models/bundle.py", "src/models/contracts.py",
    "src/models/hybrid.py", "src/models/popularity.py", "src/models/content_based.py",
    "src/models/item_knn.py", "src/models/als.py", "scripts/tune_hybrid.py", "scripts/train_models.py",
)
TEST_INPUTS = ("test_queries.parquet", "test_relevance.parquet")


def locked_policy(burst_day, k_values):
    if k_values != [5, 10, 20]:
        raise ValueError("Final evaluation requires the approved K values")
    return {
        "k": k_values,
        "metrics": ["precision", "recall", "ndcg", "map", "hit_rate", "catalog_coverage"],
        "universe": "full frozen training catalog; hybrid rescoring is bounded to its eligible head union",
        "repeat_allowed": {"candidate_mask": "training catalog", "relevance": "unique held-out recording pairs in catalog"},
        "novel": {"candidate_mask": "training catalog minus this listener's training history",
                  "relevance": "unique eligible held-out pairs minus this listener's training history"},
        "training_history": "fixed Phase 04 training histories; unseen listener history is empty",
        "ranking": "frozen model, ascending catalog index for score ties, frozen Phase 05 popularity fill",
        "denominators": {
            "eligible_query": "at least one in-catalog relevant pair after protocol and slice filters",
            "unsupported_query": "report count and omit from precision, recall, NDCG, MAP and hit-rate means",
            "precision": "hits divided by K",
            "recall": "hits divided by unique eligible relevant pairs",
            "ndcg": "binary DCG divided by ideal binary DCG at K",
            "map": "sum of precision at hit positions divided by min(K, eligible relevant pairs)",
            "hit_rate": "queries with any hit divided by eligible queries",
            "catalog_coverage": "distinct recommended items divided by frozen training catalog size",
        },
        "report": {
            "listener_cohorts": ["all", "warm", "cold"],
            "item_cohorts": "warm if training catalog index exists; otherwise cold and counted as ineligible",
            "slices": ["all", "burst_utc_day", "outside_burst_utc_day"],
            "burst_utc_day": burst_day,
            "slice_rule": "include listeners with held-out events in the slice; evaluate their same ranking against slice-local relevance",
            "fallback": "report queries with any fill, entirely fallback queries, and fallback positions",
            "unsupported": "report zero-positive queries and excluded cold positives separately",
            "user_coverage": "queries with a nonempty recommendation list divided by queries in the cohort",
            "long_tail": "report share of recommended positions in lowest 80% of train catalog by raw play count; ties by ascending catalog index",
            "latency": "WSL CPU wall time per query for both protocols, one BLAS thread, include source retrieval",
        },
    }


def _deployment_candidates(baseline, hybrid):
    source_names = (*SOURCES, "hybrid")
    evidence = {name: baseline["models"][name]["validation"] for name in SOURCES}
    evidence["hybrid"] = hybrid["selected_validation"]
    scores = {}
    for name in source_names:
        val = evidence[name]
        ndcg = val["protocols"]["repeat_allowed"]["all"]["metrics"]["10"]["ndcg"]
        if ndcg is None:
            raise ValueError("Deployment candidates require repeat-allowed validation evidence")
        scores[name] = {"validation_repeat_ndcg_at_10": ndcg,
                        "validation_p95_ms_both_protocols": val["latency_ms_both_protocols"]["p95"]}
    return {
        "rule": ("Among verified CPU models, maximize validation repeat-allowed NDCG@10. "
                 "Break ties by lower recorded validation p95 latency, then by frozen candidate order. "
                 "Final test evidence does not change selection, hyperparameters, or protocol."),
        "tie_order": list(source_names),
        "scores_frozen_for_p06_6": scores,
    }


def declared_test_inputs(feature_manifest):
    declared = feature_manifest["files"]["evaluation"]
    pinned = {name: declared[name] for name in TEST_INPUTS}
    if any(not isinstance(digest, str) or len(digest) != 64
           or any(c not in "0123456789abcdef" for c in digest) for digest in pinned.values()):
        raise ValueError("Invalid upstream test fingerprint")
    return pinned


def build_evaluation_lock():
    configs, settings, features, root, feature_manifest, _, index, baseline = approved_inputs()
    hybrid_path = root.parent / "hybrid-v1" / "manifest.json"
    hybrid = read_json(hybrid_path)
    if (
        hybrid != read_json(PAYLOAD)
        or hybrid["test_scoring"] != "frozen" or hybrid["selection_split"] != "validation"
        or hybrid["hybrid_config_sha256"] != sha256(HYBRID_CONFIG)
        or hybrid["standalone_manifest_sha256"] != settings["approved_standalone_manifest_sha256"]
        or hybrid["standalone_baseline_sha256"] != sha256(BASELINE)
    ):
        raise ValueError("Hybrid validation artifacts do not match reviewed inputs")
    best = max(hybrid["trials"], key=lambda trial: trial["selection_ndcg_at_10"])
    if (hybrid["selected_parameters"] != best["parameters"]
            or hybrid["selected_validation"]["ranking_sha256"] != best["validation"]["ranking_sha256"]
            or hybrid["effective_candidate_limit"] != best["effective_candidate_limit"]):
        raise ValueError("Selected policy differs from the highest eligible validation trial")
    plan = load_preprocessing_config()
    return {
        "version": 1, "status": "locked_pending_owner_test_authorization", "test_scoring": "frozen",
        "authorization": {
            "required": "Separate owner authorization of this reviewed lock digest before P06.4",
            "test_payload_validation": "Expected digests copied from approved Phase 04 manifest; check actual test file hashes after authorization, before scoring",
        },
        "upstream_sha256": {
            "phase03_split": index["phase03_manifest_sha256"],
            "phase04_feature_manifest": sha256(features / "manifest.json"),
            "phase05_model_manifest": settings["approved_standalone_manifest_sha256"],
            "phase05_validation_baseline": sha256(BASELINE),
            "hybrid_validation": sha256(PAYLOAD), "hybrid_private_manifest": sha256(hybrid_path),
        },
        "config_sha256": {**feature_manifest["config_sha256"], "hybrid.yaml": sha256(HYBRID_CONFIG),
                          "preprocessing.yaml": sha256(CONFIG_PATH)},
        "standalone_configuration": index["selected_configurations"],
        "standalone_manifests_sha256": index["model_manifests_sha256"],
        "standalone_payload_sha256": {name: baseline["models"][name]["file_sha256"] for name in SOURCES},
        "hybrid_configuration": {
            "parameters": hybrid["selected_parameters"], "candidate_limit_per_source": hybrid["effective_candidate_limit"],
            "component_order": list(SOURCES), "seed": hybrid["seed"], "selection_rule": hybrid["selection"],
        },
        "expected_test_input_sha256": declared_test_inputs(feature_manifest),
        "phase03_cutoffs_utc": feature_manifest["phase03_cutoffs_utc"],
        "evaluation": locked_policy(plan["comparison"]["burst_utc_day"], configs["evaluation"]["ranking"]["k_values"]),
        "deployment": _deployment_candidates(baseline, hybrid),
        "source_sha256": {name: sha256(PROJECT_ROOT / name) for name in PROTOCOL_SOURCES},
    }
