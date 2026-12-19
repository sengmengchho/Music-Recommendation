from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from scripts import hybrid_h01 as runner
from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h01 import attribution, collect, diagnose, meaningful_mask
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


def test_collect_preserves_masks_ties_and_finite_default_distinction():
    q = Query(0, np.array([0]), frozenset({0, 1, 3}), frozenset({1, 3}), 1)
    scores = ([3, 3, 2, 1], [2, 2, 1, -np.inf], None, [0, -1, 0, 0])
    sources = [SimpleNamespace(score=lambda _, v=v: None if v is None else np.array(v)) for v in scores]
    heads, supports = collect(q, sources, 2, np.array([False, True, True, False]))
    assert heads["repeat_allowed"][0].indices.tolist() == [0, 1]
    assert heads["novel"][0].indices.tolist() == [1, 2]
    assert heads["novel"][2].indices.size == 0
    assert heads["novel"][3].indices.tolist() == [2, 3]
    assert supports["novel"][3] == ({1, 3}, {1}, 3, 2, 1)
    assert meaningful_mask("als", np.array([0., 0., -1.]), np.array([False, True, True])).tolist() == [
        False, True, True]


def test_diagnose_keeps_fusion_zero_out_and_constant_heads_active():
    heads = [retrieve_head(np.array([2., 1., -np.inf, -np.inf]), 2),
             retrieve_head(np.array([-np.inf, -np.inf, 7., 7.]), 2),
             retrieve_head(None, 2), retrieve_head(None, 2)]
    evidence = [({0, 1}, {0, 1}, 2, 2, 2), ({2}, {2}, 2, 2, 2),
                (set(), set(), 0, 0, 0), (set(), set(), 0, 0, 0)]
    q = Query(0, np.array([3]), frozenset({0, 1, 2}), frozenset({0, 1, 2}), 0)
    fusion = Fusion("minmax", (.1, .4, .1, .4))
    assert fusion.active_weights(heads, 1) == pytest.approx([.2, .8, 0, 0])
    scores = fusion.score(heads, 1, 4)
    assert not np.isfinite(scores[1])
    result = RankingPolicy(np.array([1, 3, 0, 2])).rank(scores, 4)
    out = diagnose(q, "repeat_allowed", heads, evidence, scores, result, (2, 4))
    assert out["union_positives"] == 3 and out["positive_fusion_positives"] == 2
    assert out["k4.loss.native_hit"] == 2 and out["k4.loss.fill_hit"] == 1
    assert out["k4.fill_positions"] == 1
    assert out["k2.loss.in_heads_without_positive_fusion"] == 1
    assert out["k2.loss.positive_fusion_below_k"] == 1
    assert out["overlap.content_based.item_knn.one_empty"] == 1


def test_attribution_is_disjoint_when_fill_recovers_a_missing_head():
    q = set(range(7))
    ranking = SimpleNamespace(native_count=1, items=np.array([0, 3]))
    result = attribution(q, {0, 1, 2, 5, 6}, {0, 2, 5, 6}, {0, 5, 6}, {0, 6}, ranking, 2)
    assert result == {
        "native_hit": 1, "fill_hit": 1, "outside_heads_no_finite_score": 1,
        "outside_heads_finite_defaults_only": 1, "outside_heads_meaningful_score": 1,
        "in_heads_without_positive_fusion": 1, "positive_fusion_below_k": 1,
    }


def test_popularity_alone_falls_back_and_policy_mask_still_applies():
    empty = retrieve_head(None, 2)
    heads = [retrieve_head(np.array([3., 2., 1.]), 2), empty, empty, empty]
    assert Fusion("minmax", (.1, .4, .1, .4)).score(heads, 3, 3) is None
    result = RankingPolicy(np.array([0, 1, 2])).rank(None, 2, exclude=[0])
    assert result.native_count == 0 and result.items.tolist() == [1, 2]


@pytest.mark.parametrize("name", sorted(runner.FORBIDDEN))
def test_historical_test_file_guard(name):
    with pytest.raises(PermissionError):
        runner.guard_historical_test("open", (str(Path("synthetic") / name), "rb"))


def test_native_parquet_access_is_allowlisted(monkeypatch, tmp_path):
    def read_fake(path, manifest):
        runner.pq.read_table(path / "evaluation" / "test_queries.parquet")
    monkeypatch.setattr(runner, "validation_queries", read_fake)
    with pytest.raises(PermissionError, match="registered validation"):
        runner.read_validation_only(tmp_path, {})


def test_private_storage_checks_the_artifact_directory_without_modifying_ancestors(tmp_path):
    namespace = tmp_path / "namespace"
    namespace.mkdir(mode=0o755)
    root = namespace / "phase06a"
    root.mkdir(mode=0o700)
    runner.check_private(root)
    root.chmod(0o755)
    with pytest.raises(PermissionError, match="owner-only"):
        runner.check_private(root)


def test_python_audit_rejects_pathlike_historical_input():
    with pytest.raises(PermissionError):
        runner.guard_historical_test("open", (Path("synthetic/test.parquet"), "rb"))


def test_parity_failure_prevents_any_ablation_replay():
    calls = []

    def replay(drop=None):
        calls.append(drop)
        return {"scope": "validation", "ranking_sha256": "different"}, {}

    with pytest.raises(ValueError, match="ranking_sha256"):
        runner.verified_replays({"scope": "validation", "ranking_sha256": "reference"}, {}, replay)
    assert calls == [None]


@pytest.mark.parametrize(
    ("elapsed", "rss_kib", "swapped", "message"),
    [(0, 2049, 0, "RSS"), (0, 1, 1, "swap-out"), (901, 1, 0, "time")],
)
def test_budget_stops_on_resource_breach(monkeypatch, elapsed, rss_kib, swapped, message):
    budget = object.__new__(runner.Budget)
    budget.start = 0
    budget.swap = 0
    budget.rss_cap = 2 * 1024 * 1024
    budget.limits = {"seconds": 900}
    monkeypatch.setattr(runner, "monotonic", lambda: elapsed)
    monkeypatch.setattr(runner, "swap_out", lambda: swapped)
    monkeypatch.setattr(runner.resource, "getrusage", lambda _: SimpleNamespace(ru_maxrss=rss_kib))
    with pytest.raises(RuntimeError if elapsed == 0 else TimeoutError, match=message):
        budget.check()


def test_budget_registers_alarm_and_file_ceiling_with_mocked_resources(monkeypatch, tmp_path):
    calls = {}
    monkeypatch.setattr(runner, "swap_out", lambda: 0)
    monkeypatch.setattr(runner, "meminfo", lambda _: 512)
    monkeypatch.setattr(runner.shutil, "disk_usage", lambda _: SimpleNamespace(free=200))
    monkeypatch.setattr(runner.resource, "getrusage", lambda _: SimpleNamespace(ru_maxrss=0))
    monkeypatch.setattr(runner.resource, "setrlimit", lambda key, value: calls.update({key: value}))
    monkeypatch.setattr(runner.signal, "signal", lambda *_: None)
    monkeypatch.setattr(runner.signal, "alarm", lambda value: calls.update(alarm=value))
    limits = {"rss_bytes": 1024, "free_bytes_per_volume": 100, "seconds": 900, "scratch_bytes": 2048}
    budget = runner.Budget(limits, tmp_path / "run", 200)
    assert budget.rss_cap == 256
    assert calls == {"alarm": 900, runner.resource.RLIMIT_FSIZE: (2048, 2048)}
    with pytest.raises(RuntimeError, match="free space"):
        runner.Budget(limits, tmp_path / "run", 90)
