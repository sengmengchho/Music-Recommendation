import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from scripts.hybrid_h02_serving_benchmark import matched, resource_comparisons
from src.evaluation.hybrid_h02_serving import (
    Service, check_counts, digest, execute, latency_ms, request_sequence, scenario_schedule,
)
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion


def test_registered_schedule_replication():
    spec = json.loads(Path("configs/hybrid_h02_serving_benchmark.json").read_text())
    scheduled = list(scenario_schedule(spec))
    assert len(scheduled) == 110 and scheduled[:2] == [
        (256, "warm_uncached_seq", 0), (512, "warm_uncached_seq", 0)]
    assert scheduled[10:12] == [(512, "warm_uncached_seq", 1), (256, "warm_uncached_seq", 1)]
    assert scheduled[-2:] == [(512, "cold_start", 29), (256, "cold_start", 29)]
    requests = request_sequence([0, 1], spec["protocols"], 1000)
    assert requests[:4] == [(0, "repeat_allowed"), (0, "novel"), (1, "repeat_allowed"), (1, "novel")]
    assert sum(mode == "novel" for _, mode in requests) == 500


def test_serving_recomputes_uncached_and_preserves_cache_and_mask():
    calls = []
    scorer = SimpleNamespace(score=lambda user: (calls.append(user) or np.array([5., 4., 2.])))
    service = Service((scorer,)*4, RankingPolicy(np.array([0, 1, 2])), Fusion("minmax", (.25,)*4),
                      csr_matrix([[1, 0, 0]]), 2, 2, 2)
    modes = ("repeat_allowed", "novel")
    keys = request_sequence([0], modes, 2)
    reference = {key: digest(service.request(key, True)[0]) for key in keys}
    assert reference[keys[0]] != reference[keys[1]] and len(calls) == 8
    before = len(calls)
    samples, _ = execute(service, keys, True, 1, reference)
    assert len(calls) == before
    assert check_counts(samples, 2, modes, True, True) == {"repeat_allowed": 1, "novel": 1}
    samples, _ = execute(service, keys, False, 2, reference)
    assert len(calls) == before + 8
    with pytest.raises(ValueError, match="mismatched"):
        check_counts(samples, 2, modes, True, True)
    with pytest.raises(ValueError, match="output"):
        execute(service, keys, False, 1, dict.fromkeys(keys, "wrong"))
    cold_out, hit = service.request((-1, "novel"), False)
    assert cold_out and not hit and len(calls) == before + 12


def test_guardrails_check_every_protocol_and_scenario():
    spec = {"scenarios": {"warm_uncached_seq": 1}, "arms": [256, 512],
            "protocols": ["repeat_allowed", "novel"]}
    def row(peak, repeat, novel):
        return {"peak_tree_rss_kib": peak, "latency": {"repeat_allowed": {"p95": repeat},
                                                     "novel": {"p95": novel}}}
    data = {("warm_uncached_seq", 256): [row(10, 5, 10)], ("warm_uncached_seq", 512): [row(11, 5, 12)],
            ("cold_start", 256): [row(10, 5, 10)], ("cold_start", 512): [row(11, 5, 12)]}
    measures = resource_comparisons(data, spec)
    assert sum(not x["passed"] for x in measures) == 1
    assert not next(x for x in measures if x.get("protocol") == "novel")["passed"]
    assert "p99" not in latency_ms([1, 2, 3], False)
    with pytest.raises(ValueError, match="drifted"):
        matched({"work": "one"}, {"work": "two"}, ("work",))
