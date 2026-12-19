"""Artificial data only. No calls to the live entry point."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from experiments.discovery_d02 import comparison as comp
from experiments.discovery_d02.inputs import queries, validate_cutoff
from experiments.discovery_d02.isolation import Inputs, snapshot
from experiments.discovery_d02.runner import CONFIG, ROOT, GIB, enforce, scratch_bytes, supervise
from src.evaluation.benchmark import Query
from src.evaluation.novel_discovery import candidate_policy, pairing_key
from src.models.contracts import Ranking, RankingPolicy

SPEC = json.loads(CONFIG.read_bytes())


@pytest.fixture
def parquet(tmp_path):
    path = tmp_path / "allowed.parquet"
    pq.write_table(pa.table({"fixture": [42]}), path)
    return path, {path.name: hashlib.sha256(path.read_bytes()).hexdigest()}


def test_verified_handle_and_replacement(parquet):
    path, pins = parquet
    data = Inputs(path.parent, pins, [path.name])
    replacement = path.with_name("other.parquet")
    pq.write_table(pa.table({"fixture": [999]}), replacement)
    replacement.replace(path)
    assert pq.ParquetFile(data.take(path.name)).read(use_threads=False).to_pylist() == [{"fixture": 42}]
    with pytest.raises(PermissionError):
        snapshot(path.parent, pins, path.name)


def test_swap_during_verification(parquet, monkeypatch):
    path, pins = parquet
    real = hashlib.sha256

    def replace(data):
        replacement = path.with_name("different.parquet")
        replacement.write_bytes(data)
        replacement.replace(path)
        return real(data)

    monkeypatch.setattr(hashlib, "sha256", replace)
    with pytest.raises(PermissionError):
        snapshot(path.parent, pins, path.name)


def test_unauthorized_inputs(parquet):
    path, pins = parquet
    with pytest.raises(PermissionError):
        snapshot(path.parent, {path.name: "0" * 64}, path.name)
    other = path.rename(path.with_name("renamed.parquet"))
    with pytest.raises(PermissionError):
        snapshot(path.parent, pins, other.name)
    path.symlink_to(other)
    with pytest.raises(PermissionError):
        snapshot(path.parent, pins, path.name)
    path.unlink()
    path.mkdir()
    with pytest.raises(PermissionError):
        snapshot(path.parent, pins, path.name)
    for name in ("../x.parquet", "/tmp/x.npy", "test.parquet", "unknown.csv"):
        with pytest.raises(PermissionError):
            snapshot(path.parent, {name: "a"}, name)


def test_native_isolation(parquet):
    path, pins = parquet
    code = """
import sys, socket, os, json
from pathlib import Path
from experiments.discovery_d02.inputs import table
from experiments.discovery_d02.isolation import Inputs, restrict
import pyarrow.parquet as pq
import pyarrow.dataset as ds
p=Path(sys.argv[1])
restrict()
data=Inputs(p.parent,json.loads(sys.argv[2]),[p.name])
restrict(decoding=True)
assert table(data.take(p.name)).to_pylist() == [{"fixture":42}]
for attempt in (lambda: pq.ParquetFile(str(p)).read(), lambda: ds.dataset(str(p.parent),format="parquet").to_table(),
                lambda: os.listdir(p.parent), lambda: open(p,"rb"), socket.socket):
    try:
        attempt()
    except (PermissionError,OSError) as error:
        assert "permitted" in str(error).lower() or "denied" in str(error).lower(), str(error)
    else:
        raise AssertionError("Isolation bypass")
"""
    subprocess.run([sys.executable, "-B", "-c", code, str(path), json.dumps(pins)], cwd=ROOT,
                   check=True, timeout=90)


def test_cold_pairing_and_relevance():
    index, pairs = [], []
    for i, uid in enumerate([11, 12]):
        index.append(dict(user_id=uid, listener_index=-1, relevance_offset=i, relevance_pairs=1,
                          history_items=0, repeat_allowed_catalog_pairs=1, novel_catalog_pairs=1))
        pairs.append(dict(user_id=uid, listener_index=-1, catalog_index=0, recording_key="track",
                          prior_training_pair=False, repeat_allowed_catalog_positive=True,
                          novel_catalog_positive=True))
    args = ({}, pa.array(["track"]), None)
    assert [uid for uid, _ in queries(index, pairs, *args)] == ["11", "12"]
    with pytest.raises(ValueError):
        queries(index[:1], pairs, *args)
    with pytest.raises(ValueError):
        queries(index, pairs[::-1], *args)
    with pytest.raises(ValueError):
        queries(index, [dict(pairs[0], prior_training_pair=True), pairs[1]], *args)
    with pytest.raises(ValueError):
        queries([index[0], dict(index[1], user_id=11)], [pairs[0], pairs[0]], *args)
    with pytest.raises(ValueError):
        validate_cutoff({"phase03_cutoffs_utc": {}}, "fake")


class FixtureSource:
    def score(self, listener):
        return np.arange(520, dtype=float) if listener >= 0 else None


@pytest.fixture
def artificial():
    records = [(str(i), Query(i, np.array([0]), frozenset({0, 519}), frozenset({519}), 0))
               for i in range(100)]
    sources = [FixtureSource() for _ in range(4)]
    policy = RankingPolicy(np.arange(520))
    small, large = comp.retrieve(records, sources, 520)
    hashes = {}
    keys = [pairing_key(*r) for r in records]
    for arm in comp.REFERENCES:
        rows, _ = comp.rank_arm(arm, records, large if arm == "h02" else small, policy,
                                candidate_policy(SPEC["candidate"]), sources[2], keys)
        hashes[arm] = comp.ordered_hash(rows)
    anchors = dict(combined_ranking_sha256=hashes, heads_256=comp.head_hashes(small),
                   denominators={arm: comp.denominators(records) for arm in comp.REFERENCES})
    return records, sources, policy, SPEC, anchors


def test_five_synthetic_arms(artificial):
    rows, proof = comp.evaluate(*artificial)
    assert len(proof["protocols"]) == 5
    assert proof["h02_512"] == proof["combined_512"]
    assert proof["heads_256"] != proof["combined_512"]
    for arm in proof["protocols"].values():
        assert set(arm) == set(comp.PROTOCOLS)
        assert all(set(value) == {"order", "boundary", "pairing"} for value in arm.values())
    result = comp.summarize(artificial[0], rows, np.arange(520), {})
    assert not result["decision"]["quality"]


def test_fail_closed_before_candidate(artificial, monkeypatch):
    original = comp.retrieve
    def guarded(*args, **kwargs):
        assert not kwargs.get("candidate")
        return original(*args, **kwargs)
    monkeypatch.setattr(comp, "retrieve", guarded)
    anchors = artificial[-1]
    for name in comp.REFERENCES:
        old = anchors["combined_ranking_sha256"][name]
        anchors["combined_ranking_sha256"][name] = "wrong"
        with pytest.raises(ValueError, match="fallback"):
            comp.evaluate(*artificial)
        anchors["combined_ranking_sha256"][name] = old
    anchors["heads_256"]["novel"]["union"] = "wrong"
    with pytest.raises(ValueError, match="256"):
        comp.evaluate(*artificial)
    anchors["denominators"]["h02"]["novel"]["warm"][2] += 1
    with pytest.raises(ValueError, match="support"):
        comp.evaluate(*artificial)


def test_512_retrieval_drift(artificial, monkeypatch):
    original = comp.retrieve
    def drift(*args, **kwargs):
        small, large = original(*args, **kwargs)
        if kwargs.get("candidate"):
            large[0]["novel"].pop()
        return small, large
    monkeypatch.setattr(comp, "retrieve", drift)
    with pytest.raises(ValueError, match="512"):
        comp.evaluate(*artificial)


def test_boundary_only_change():
    def signature(native):
        return comp.ordered_hash({m: [(Ranking(np.array([1, 2]), native), {})] for m in comp.PROTOCOLS})
    assert signature(1) != signature(2)


def test_holm_and_both_required():
    paired = {arm: {mode: dict(noninferiority_pass=True, minimum_gain_pass=True, ci95=[.001, .003],
                                permutation_one_sided_p=p) for mode in comp.PROTOCOLS}
              for arm, p in zip(comp.PRIMARY, [.024, .045])}
    practical = dict.fromkeys(comp.PRIMARY, True)
    result = comp.decisions(paired, practical)
    assert result["quality"] and result["holm"] == dict.fromkeys(comp.PRIMARY, .048)
    practical["item_knn"] = False
    assert not comp.decisions(paired, practical)["quality"]
    paired["frozen"]["repeat_allowed"]["noninferiority_pass"] = False
    assert not comp.decisions(paired, dict.fromkeys(comp.PRIMARY, True))["quality"]


def test_limits_and_scratch(tmp_path):
    good = [1, GIB, 2*GIB, 0, 8*GIB, 8*GIB, 0]
    enforce(*good)
    for i, bad in enumerate([900, GIB+1, GIB, GIB+1, GIB, GIB, 1]):
        args = good.copy()
        args[i] = bad
        with pytest.raises(RuntimeError):
            enforce(*args)
    (tmp_path / "nested").mkdir()
    with (tmp_path / "nested" / "sparse").open("wb") as stream:
        stream.truncate(GIB + 1)
    assert scratch_bytes(tmp_path) > GIB


def test_supervisor_terminates_and_reaps(tmp_path, monkeypatch):
    import experiments.discovery_d02.runner as runner
    tmp_path.chmod(0o700)
    from types import SimpleNamespace
    monkeypatch.setattr(runner.shutil, "disk_usage", lambda path: SimpleNamespace(free=12*GIB))
    child = []
    spawn = subprocess.Popen
    def start(*args, **kwargs):
        child.append(spawn(*args, **kwargs))
        return child[-1]
    monkeypatch.setattr(subprocess, "Popen", start)
    monkeypatch.setattr(runner, "scratch_bytes", lambda directory: GIB+1 if child else 0)
    with pytest.raises(RuntimeError, match="resource"):
        supervise([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, tmp_path, 10*GIB)
    assert child[0].poll() is not None and not list(tmp_path.iterdir())
