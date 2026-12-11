"""Check the predeclared selection order and unresolved eligibility behavior."""

import pytest

from scripts.select_deployment import select


@pytest.fixture
def evidence():
    scores = {
        name: {"validation_repeat_ndcg_at_10": ndcg, "validation_p95_ms_both_protocols": p95}
        for name, ndcg, p95 in (("a", 0.1, 1), ("b", 0.2, 500), ("c", 0.2, 800))
    }
    return {"tie_order": ["c", "b", "a"], "scores_frozen_for_p06_6": scores}


def test_select_prioritizes_quality_then_latency(evidence):
    assert select(evidence, dict.fromkeys("abc", True)) == "b"


def test_select_uses_frozen_order_for_exact_ties(evidence):
    scores = evidence["scores_frozen_for_p06_6"]
    scores["c"].update(scores["b"])
    assert select(evidence, dict.fromkeys("abc", True)) == "c"


def test_select_excludes_resolved_cpu_ineligible_candidate(evidence):
    assert select(evidence, {"a": True, "b": False, "c": True}) == "c"


@pytest.mark.parametrize("eligibility", [{"a": True, "b": True}, {"a": True, "b": True, "c": None}])
def test_select_rejects_unresolved_eligibility(evidence, eligibility):
    with pytest.raises(ValueError, match="Incomplete deployment evidence|CPU eligibility is unresolved"):
        select(evidence, eligibility)
