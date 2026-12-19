"""Fabricated rank lists only. Never instantiate a model or load a dataset."""
import copy
from hashlib import sha256
import json
import os
import subprocess
import sys

import numpy as np
import pytest

from experiments.discovery_d02.comparison import summarize, ordered_hash, head_hashes
from experiments.discovery_e01 import runner
from experiments.discovery_e01.evidence import attribution, movement, private_payload
from experiments.discovery_e01.public import public_aggregate
from experiments.discovery_e01.verify import ARMS, MODES, check_records, read_private, recompute
from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h02 import score_readout
from src.evaluation.novel_discovery import pairing_key, protocol_evidence
from src.models.contracts import Ranking
from src.models.hybrid import Head


def head(indices):
    return Head(np.array(indices, dtype=np.int32), np.ones(len(indices)))


@pytest.fixture(scope="module")
def saved():
    records = []
    rows = {arm: {m: [] for m in MODES} for arm in ARMS}
    heads = [head([1, 2]), head([2, 3]), head([2, 4]), head([4])]
    for i in range(104):
        warm = i < 102
        history = np.arange(100, 10101 if i % 2 else 101) if warm else np.array([], dtype=int)
        novel = frozenset({1, 2, 3, 4, 5}) if i != 101 else frozenset()
        repeat = novel | ({100} if warm else set())
        query = Query(i if warm else -1, history, repeat, novel, 0)
        records.append((f"mock-private-{i}", query))
        for j, arm in enumerate(ARMS):
            for mode in MODES:
                items = np.arange(10, 30)
                if i % (7 - j) == 0:
                    items[i % 9] = 1
                if mode == "repeat_allowed" and warm:
                    items[9] = 100
                items[19] = 5
                rank = Ranking(items, 19)
                scores = np.full(128, -np.inf)
                scores[[1, 2, 4]] = 1
                readout = score_readout(getattr(query, mode), heads, scores, rank, (5, 10, 20))
                rows[arm][mode].append((rank, readout))
    keys = [pairing_key(*record) for record in records]
    proofs = {arm: {mode: protocol_evidence(mode, keys, [r for r, _ in rows[arm][mode]])
                    for mode in MODES} for arm in ARMS}
    result = summarize(records, rows, np.arange(10101), {})
    groups = [dict.fromkeys(MODES, heads) for _ in records]
    result.update(source_attribution={"256": attribution(records, groups), "512": attribution(records, groups)},
                  rank_changes=movement(records, rows))
    proof = dict(protocols=proofs, ordered={arm: ordered_hash(ranks) for arm, ranks in rows.items()},
                 heads_256=head_hashes(groups), h02_512=head_hashes(groups), combined_512=head_hashes(groups))
    return private_payload(records, rows, proof, result, "fixture")


def write(tmp_path, data):
    tmp_path.chmod(0o700)
    path = tmp_path / "evidence.json"
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as stream:
        json.dump(data, stream, allow_nan=False)
    return path, sha256(path.read_bytes()).hexdigest()


def test_precision_reconstruction(saved, tmp_path):
    path, fingerprint = write(tmp_path, saved)
    loaded, paired, decision = read_private(path, fingerprint, "fixture")
    assert loaded == saved
    assert paired == saved["result"]["paired"]
    assert decision == saved["result"]["decision"]
    assert loaded["listeners"]["novel"][101]["scores"]["combined"] is None
    assert loaded["listeners"]["novel"][0]["scores"]["combined"]["ndcg"].hex() == (
        saved["listeners"]["novel"][0]["scores"]["combined"]["ndcg"].hex())
    assert b"mock-private" not in path.read_bytes()
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="fingerprint"):
        read_private(path, fingerprint, "fixture")
    path.chmod(0o644)
    with pytest.raises(ValueError, match="Unprotected"):
        read_private(path, fingerprint, "fixture")


@pytest.mark.parametrize("defect", ["missing", "duplicate", "reorder", "band", "delta", "proof", "arm", "setting", "head", "order_hash"])
def test_reject_incomplete(saved, defect):
    data = copy.deepcopy(saved)
    rows = data["listeners"]["novel"]
    if defect == "missing":
        rows.pop()
    elif defect == "duplicate":
        rows[1] = rows[0]
    elif defect == "reorder":
        rows.reverse()
    elif defect == "band":
        rows[0]["band"] = "long"
    elif defect == "delta":
        rows[0]["delta"]["frozen"]["ndcg"] += .125
    elif defect == "proof":
        del data["proof"]["protocols"]["combined"]["novel"]["boundary"]
    elif defect == "head":
        del data["proof"]["h02_512"]["novel"]["union"]
    elif defect == "order_hash":
        del data["proof"]["ordered"]["item_knn"]
    elif defect == "arm":
        del rows[0]["scores"]["h02"]
    else:
        data["settings"]["seed"] = 17
    with pytest.raises(ValueError):
        check_records(data)


def test_independent_verifier_rejects_forged_summary(saved):
    data = copy.deepcopy(saved)
    data["result"]["decision"]["quality"] = not data["result"]["decision"]["quality"]
    with pytest.raises(ValueError, match="decision"):
        recompute(data)


def test_public_separation(saved):
    public = json.dumps(public_aggregate(saved), allow_nan=False)
    for row in saved["listeners"]["novel"]:
        assert row["token"] not in public
    assert "mock-private" not in public and "boundary" not in public
    for key in ("listeners", "proof"):
        corrupt = copy.deepcopy(saved)
        corrupt["result"][key] = saved[key]
        with pytest.raises(ValueError):
            public_aggregate(corrupt)
    corrupt = copy.deepcopy(saved)
    corrupt["result"]["metrics"]["frozen"]["novel"]["warm"]["token"] = "redacted"
    with pytest.raises(ValueError):
        public_aggregate(corrupt)


def test_sources_and_reach(saved):
    reach = saved["result"]["source_attribution"]["512"]["novel"]
    assert reach["pairs"] == dict(eligible=515, absent=103, union=412, shared=206, exclusive=206)
    assert reach["sources"]["popularity"] == dict(shared=103, exclusive=103)
    assert reach["sources"]["content_based"] == dict(shared=103, exclusive=103)
    assert reach["sources"]["item_knn"] == dict(shared=206, exclusive=0)
    assert reach["sources"]["als"] == dict(shared=103, exclusive=0)
    all_rows = saved["result"]["metrics"]["combined"]["novel"]["all"]
    assert all_rows["positive_fusion_positives"] == 309
    assert all_rows["metrics"]["20"]["fill_hits"] == 103
    assert all_rows["metrics"]["20"]["native_hits"] > 0


def test_movements():
    query = Query(0, np.array([], dtype=int), frozenset(range(6)), frozenset(range(6)), 0)
    rows = {}
    for arm in ARMS:
        ids = [1, 0, 2, 4, 9] if arm == "combined" else [0, 1, 2, 3, 9]
        rows[arm] = {mode: [(Ranking(np.array(ids), 5), {})] for mode in MODES}
    changes = movement([("artificial", query)], rows)
    for arm in ARMS[:-1]:
        for mode in MODES:
            for k in ("5", "10", "20"):
                assert changes[arm][mode][k] == dict(entered=1, exited=1, moved_up=1, moved_down=1, same_position=1)


def test_resource_cleanup(tmp_path, monkeypatch):
    from types import SimpleNamespace
    tmp_path.chmod(0o700)
    monkeypatch.setattr(runner.shutil, "disk_usage", lambda _: SimpleNamespace(free=10 * runner.GIB))
    processes = []
    spawn = subprocess.Popen
    def capture(*args, **kwargs):
        processes.append(spawn(*args, **kwargs))
        return processes[-1]
    monkeypatch.setattr(subprocess, "Popen", capture)
    monkeypatch.setattr(runner, "scratch_bytes", lambda _: runner.GIB + 1 if processes else 0)
    with pytest.raises(RuntimeError, match="resource"):
        runner.supervise([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, tmp_path, 10*runner.GIB)
    assert processes[0].poll() is not None and not list(tmp_path.iterdir())


def test_clean_process_evidence_only(saved, tmp_path):
    path, fingerprint = write(tmp_path, saved)
    code = '''
import sys
from pathlib import Path
from experiments.discovery_e01.verify import read_private
from experiments.discovery_e01.public import public_aggregate
evidence, _, _ = read_private(Path(sys.argv[1]), sys.argv[2], "fixture")
public_aggregate(evidence)
assert not any(module.startswith(("src.models", "pyarrow", "src.features")) for module in sys.modules)
'''
    subprocess.run([sys.executable, "-B", "-c", code, str(path), fingerprint], check=True, timeout=60)


def test_supervisor_roundtrip(saved, tmp_path, monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(runner.shutil, "disk_usage", lambda _: SimpleNamespace(free=10 * runner.GIB))
    source = tmp_path / "fixture"
    source.mkdir(mode=0o700)
    path, expected = write(source, saved)
    target = tmp_path / "isolated"
    target.mkdir(mode=0o700)
    command = [sys.executable, "-B", "-c",
               "import sys; sys.stdout.buffer.write(open(sys.argv[1], 'rb').read())", str(path)]
    report = runner.supervise(command, target, tmp_path, 10 * runner.GIB)
    assert report["evidence_sha256"] == expected
    assert report["peak_scratch_bytes"] >= path.stat().st_size
    read_private(target / "evidence.json", expected, "fixture")
