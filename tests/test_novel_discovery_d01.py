import json
from pathlib import Path
import stat

import numpy as np
import pytest

from scripts.novel_discovery_d01 import CONFIG, MANIFEST, ROOT, check_budget, reject_test, verify_pins
from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h03 import weighted_rrf
from src.evaluation.novel_discovery import (
    candidate_policy, nested_heads, pairing_key, protocol_evidence, require_paired, retain_evidence, synthetic_rank,
)
from src.models.contracts import Ranking, RankingPolicy


SPEC = json.loads((ROOT / CONFIG).read_bytes())
RULE = SPEC["candidate"]


def test_prefix_mask_ties_and_boundary():
    small, large = nested_heads(np.ones(520), [0, 1])
    assert small.indices.tolist() == list(range(2, 258))
    assert large.indices.tolist() == list(range(2, 514))
    for history, weights in [(9999, RULE["short"]), (10000, RULE["short"]), (10001, RULE["long"])]:
        assert candidate_policy(RULE).active_weights([small] * 4, history) == pytest.approx(weights)
    with pytest.raises(ValueError):
        candidate_policy(dict(RULE, short=[.1, .4, .2, .3]))


def test_rrf_missing_and_fallback():
    source = np.array([3., 2., -np.inf, -np.inf])
    other = np.array([-np.inf, 3., 2., -np.inf])
    vectors = [source, other, None, None]
    heads = [nested_heads(v, ())[1] for v in vectors]
    scores = weighted_rrf(heads, candidate_policy(RULE), 1, 4, 60)
    assert scores[:3] == pytest.approx([.2, .8 + .2 * 61 / 62, .8 * 61 / 62])
    assert np.isneginf(scores[3])
    policy = RankingPolicy(np.array([3, 2, 1, 0]))
    assert synthetic_rank(vectors, [0], "novel", policy, RULE).items.tolist() == [1, 2, 3]
    for data, history in [(vectors, []), ([source, None, None, None], [0])]:
        rank = synthetic_rank(data, history, "repeat_allowed", policy, RULE)
        assert rank.native_count == 0 and rank.items.tolist() == [3, 2, 1, 0]


def key(identity="fixture", positive=1):
    return pairing_key(identity, Query(0, np.array([0]), frozenset({0, positive}), frozenset({positive}), 0))


def test_exact_pairing_rejects_equal_counts():
    for alternate in ([key("other")], [key(positive=2)], [], [key(), key()]):
        with pytest.raises(ValueError):
            require_paired([key()], alternate)
    with pytest.raises(ValueError):
        require_paired([key(), key()], [key(), key()])


def test_separate_digests_and_exclusive_storage(tmp_path):
    def evidence(mode="novel", items=(1, 2), native=1):
        return protocol_evidence(mode, [key()], [Ranking(np.array(items), native)])

    original = evidence()
    assert original == evidence()
    assert original["order"] != evidence(items=(2, 1))["order"]
    assert original["order"] == evidence(native=0)["order"]
    assert original["boundary"] != evidence(native=0)["boundary"]
    assert original["pairing"] != evidence("repeat_allowed")["pairing"]
    data = {"novel": original, "repeat_allowed": evidence("repeat_allowed")}
    tmp_path.chmod(0o755)
    with pytest.raises(PermissionError):
        retain_evidence(tmp_path, data)
    tmp_path.chmod(0o700)
    retain_evidence(tmp_path, data)
    saved = tmp_path / "digests.json"
    assert stat.S_IMODE(saved.stat().st_mode) == 0o600 and json.loads(saved.read_bytes()) == data
    with pytest.raises(FileExistsError):
        retain_evidence(tmp_path, data)


def test_manifest_coverage_and_mutations():
    pins = json.loads((ROOT / MANIFEST).read_bytes())["files"]
    verify_pins(ROOT, pins)
    for helper in ("src/config.py", "src/preprocessing/clean.py", "src/preprocessing/finalize.py"):
        partial = pins.copy()
        del partial[helper]
        with pytest.raises(ValueError, match="coverage"):
            verify_pins(ROOT, partial)
    with pytest.raises(ValueError, match="Changed"):
        verify_pins(ROOT, {**pins, CONFIG: "0" * 64})


@pytest.mark.parametrize("name", ["test.parquet", "test_queries.parquet", "test_relevance.parquet",
                                  "phase06_test_evaluation.json", "phase06_test_analysis.md"])
def test_forbidden_names(name):
    with pytest.raises(PermissionError):
        reject_test("open", (Path("dummy") / name,))


@pytest.mark.parametrize("change", [dict(rss=101), dict(scratch=2**30 + 1), dict(swap_delta=1),
                                    dict(linux_free=1), dict(windows_free=1),
                                    dict(available=2**34, rss=2**31 + 1)])
def test_resource_boundaries(change):
    data = dict(available=200, rss=100, windows_free=2**33, linux_free=2**33, scratch=0, swap_delta=0)
    check_budget(SPEC["limits"], **data)
    with pytest.raises(RuntimeError):
        check_budget(SPEC["limits"], **(data | change))
