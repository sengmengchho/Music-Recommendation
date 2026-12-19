import json
from pathlib import Path

import numpy as np

from scripts.hybrid_h03_serving_worker import RRF, reference_rrf
from src.evaluation.hybrid_h02_serving import scenario_schedule
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


def test_rrf_service_matches_sparse_oracle_and_cold_fill():
    frozen = Fusion("minmax", (.1, .4, .1, .4))
    empty = retrieve_head(None, 3)
    heads = [retrieve_head(np.array([3., 3., 2., -np.inf]), 3),
             retrieve_head(np.array([-np.inf, 4., -np.inf, 3.]), 3), empty, empty]
    adapter = RRF(frozen, 60)
    np.testing.assert_array_equal(adapter.score(heads, 1, 4), reference_rrf(frozen, heads, 1, 4, 60))
    assert adapter.score(heads, 0, 4) is None
    assert reference_rrf(frozen, heads, 0, 4, 60) is None
    policy = RankingPolicy(np.array([3, 2, 0, 1]))
    assert policy.rank(adapter.score(heads, 0, 4), 2).items.tolist() == [3, 2]


def test_h03_registration_reuses_all_h02_workload_controls():
    a = json.loads(Path("configs/hybrid_h02_serving_benchmark.json").read_text())
    b = json.loads(Path("configs/hybrid_h03_serving_benchmark.json").read_text())
    fields = ("scenarios", "restarts", "measured_per_restart", "cold_observations",
              "warm_seed", "warm_keys", "warmup_count", "protocols", "k", "cache_max_entries",
              "frozen_policy", "limits")
    assert all(a[key] == b[key] for key in fields)
    assert b["head_limit"] == 256 and b["rrf_constant"] == 60
    slots = list(scenario_schedule(b))
    translate = {"minmax256": 256, "rrf60_256": 512}
    assert [(translate[arm], workload, block) for arm, workload, block in slots] == list(scenario_schedule(a))
    assert len(slots) == 110
