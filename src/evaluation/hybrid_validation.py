"""Frozen Phase 05 inputs and validation-only candidate preparation."""

from importlib import import_module
from time import monotonic

from src.config import CONFIG_DIR, PROJECT_ROOT, load_yaml
from src.evaluation.benchmark import PROTOCOLS
from src.models.bundle import model_inputs, verify_model
from src.models.hybrid import Fusion, Head, SOURCES, retrieve_head
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json
from scripts.train_models import MODELS, load_policy


HYBRID_CONFIG = CONFIG_DIR / "hybrid.yaml"
BASELINE = PROJECT_ROOT / "reports" / "phase05_model_comparison.json"
PAYLOAD = PROJECT_ROOT / "reports" / "phase06_hybrid_validation.json"


def approved_inputs():
    configs, _, features, root, feature_manifest, validation = model_inputs()
    settings = load_yaml(HYBRID_CONFIG)
    stand_path = root / "manifest.json"
    if sha256(stand_path) != settings["approved_standalone_manifest_sha256"]:
        raise ValueError("Phase 05 model index changed")
    index = read_json(stand_path)
    if (index["phase04_manifest_sha256"] != sha256(features / "manifest.json")
            or index["comparison_sha256"] != sha256(BASELINE) or index["test_scoring"] != "frozen"
            or set(index["model_manifests_sha256"]) != set(SOURCES)):
        raise ValueError("Frozen standalone lineage or baseline differs")
    baseline = read_json(BASELINE)
    for name in SOURCES:
        metadata = verify_model(root / name, feature_manifest, name)
        if (index["model_manifests_sha256"][name] != sha256(root / name / "manifest.json")
                or index["selected_configurations"][name] != metadata["selected_configuration"]
                or baseline["models"][name]["configuration"] != metadata["selected_configuration"]):
            raise ValueError("Frozen standalone configuration or artifact changed")
    return configs, settings, features, root, feature_manifest, validation, index, baseline


def load_sources(root, features, feature_manifest):
    scorers = []
    for name in SOURCES:
        model = getattr(import_module(f"src.models.{name}"), MODELS[name])
        scorers.append(model.load(root / name, features, feature_manifest)
                       if name in ("content_based", "item_knn") else model.load(root / name))
    return tuple(scorers), load_policy(root, feature_manifest)


def get_heads(query, sources, cap, catalog_size):
    heads = {mode: [] for mode in PROTOCOLS}
    for scorer in sources:
        raw = scorer.score(query.listener) if query.listener >= 0 and len(query.history) else None
        if raw is not None and raw.shape != (catalog_size,):
            raise ValueError("Source score axis differs from the frozen catalog")
        for mode in PROTOCOLS:
            heads[mode].append(retrieve_head(raw, cap, query.history if mode == "novel" else ()))
    return heads


def cache_heads(queries, sources, cap, size):
    start = monotonic()
    result = {id(query): get_heads(query, sources, cap, size) for query in queries}
    bytes_used = sum(head.indices.nbytes + head.scores.nbytes
                     for query_heads in result.values() for heads in query_heads.values() for head in heads)
    return result, round(monotonic() - start, 2), bytes_used


def build_fusion(trial, cap):
    size = trial.get("candidate_limit", cap)
    if type(size) is not int or not 1 <= size <= cap:
        raise ValueError("Trial candidate limit exceeds the bounded retrieval cap")
    return Fusion(trial["normalizer"], trial["weights"], trial.get("short_weights"),
                  trial.get("short_history_max", 0)), size


def _rank(fusion, cap, ranker, query, mode, n, heads):
    bounded = tuple(Head(head.indices[:cap], head.scores[:cap]) for head in heads[mode])
    scores = fusion.score(bounded, len(query.history), len(ranker.popularity_order))
    return ranker.rank(scores, n, exclude=query.history if mode == "novel" else ())


def cached_ranker(fusion, cap, ranker, cache):
    def rank(query, mode, n):
        return _rank(fusion, cap, ranker, query, mode, n, cache[id(query)])
    return rank


def live_ranker(fusion, cap, ranker, sources):
    previous = None
    heads = None

    def rank(query, mode, n):
        nonlocal previous, heads
        if previous is not query:
            heads = get_heads(query, sources, cap, len(ranker.popularity_order))
            previous = query
        return _rank(fusion, cap, ranker, query, mode, n, heads)

    return rank


def assert_common_denominators(hybrid, baseline):
    fields = ("queries", "eligible_queries", "unsupported_queries", "eligible_catalog_positives", "cold_item_positives")
    for name in SOURCES:
        standalone = baseline["models"][name]["validation"]
        for mode in PROTOCOLS:
            for cohort in ("all", "warm", "cold"):
                expected = standalone["protocols"][mode][cohort]
                actual = hybrid["protocols"][mode][cohort]
                if any(actual[field] != expected[field] for field in fields):
                    raise ValueError("Hybrid and standalone evaluation denominators differ")
