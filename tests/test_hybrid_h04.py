import numpy as np
import pytest
from src.evaluation.hybrid_h04 import assert_repeat_parity, endpoint_statistics, final_holm, novel_fusion, score_policy
from src.models.contracts import Ranking, RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


def test_registered_weights_boundary_and_renormalization():
    control = Fusion("minmax", (.1,.2,.4,.3), (.1,.4,.1,.4), 10000)
    trial = novel_fusion(control, dict(long_weights=[.1,.2,.5,.2], short_weights=[.1,.4,.2,.3], history_threshold=10000))
    head = retrieve_head(np.array([2., 1., 0.]), 2, [0])
    empty = retrieve_head(None, 2)
    assert head.indices.tolist() == [1,2]
    assert trial.active_weights([head]*4,10000) == pytest.approx([.1,.4,.2,.3])
    assert trial.active_weights([head]*4,10001) == pytest.approx([.1,.2,.5,.2])
    assert trial.active_weights([head,empty,head,empty],10000) == pytest.approx([1/3,0,2/3,0])
    assert score_policy(control,trial,True,"repeat_allowed") is control
    assert score_policy(control,trial,True,"novel") is trial
    assert trial.score([head,empty,empty,empty],1,3) is None
    r = RankingPolicy(np.array([0,2,1])).rank(None,2,exclude=[0])
    assert r.native_count == 0 and r.items.tolist() == [2,1]
    assert_repeat_parity(r,r)
    with pytest.raises(ValueError,match="boundary"):
        assert_repeat_parity(r,Ranking(r.items,1))


def test_final_holm_and_novel_primary():
    assert final_holm(.01,.02,.03)["adjusted"] == pytest.approx({"H02":.03,"H03":.04,"H04":.04})
    cfg = dict(seed=42,bootstrap_replicates=100,permutation_replicates=100)
    r = endpoint_statistics([.01]*10,[.02]*10,[0]*10,cfg,"novel")
    assert r["noninferiority_margin"] == pytest.approx(.0005)
    assert "permutation_one_sided_p" in r
    assert "permutation_one_sided_p" not in endpoint_statistics([.01]*10,[.01]*10,[0]*10,cfg,"repeat_allowed")
