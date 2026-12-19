"""Reconstruct discovery statistics from an owner-only evidence file. No scorer imports."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat

import numpy as np

PRIMARY = ("frozen", "item_knn")
ARMS = (*PRIMARY, "h02", "h03", "combined")
MODES = ("repeat_allowed", "novel")
FIELDS = ("ndcg", "hit_rate", "recall")
SETTINGS = dict(seed=42, bootstrap=10000, permutation=100000, correction="add-one",
                strata=["long", "short"], history_max=10000, k=10, family=list(PRIMARY),
                generator="PCG64", bootstrap_chunk=1000, permutation_chunk=2000)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def binding(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(encoded.encode()).hexdigest()


def check_records(evidence):
    require(evidence["settings"] == SETTINGS, "Estimator settings changed")
    require(set(evidence["listeners"]) == set(MODES), "Missing protocol")
    require(set(evidence["proof"]["protocols"]) == set(ARMS), "Missing arm proof")
    proof = evidence["proof"]
    require(set(proof["ordered"]) == set(ARMS)
            and all(re.fullmatch("[0-9a-f]{64}", value) for value in proof["ordered"].values()),
            "Incomplete ranking fingerprint")
    for label in ("heads_256", "h02_512", "combined_512"):
        require(set(proof[label]) == set(MODES), "Missing protocol fingerprints")
        for hashes in proof[label].values():
            require(set(hashes) == {"heads", "union"}
                    and all(re.fullmatch("[0-9a-f]{64}", value) for value in hashes.values()),
                    "Missing head fingerprint")
    require(proof["h02_512"] == proof["combined_512"], "Retrieval fingerprint mismatch")
    shared = None
    for mode in MODES:
        rows = evidence["listeners"][mode]
        order = [(row["token"], row["band"]) for row in rows]
        require(len(rows) == evidence["count"] and len({key for key, _ in order}) == len(rows),
                "Missing or duplicate listener")
        require(shared is None or shared == order, "Listener order or history band mismatch")
        shared = order
        for position, row in enumerate(rows):
            require(position == row["position"] and re.fullmatch("[0-9a-f]{32}", row["token"]),
                    "Invalid order or opaque ID")
            require(row["band"] in ("cold", "short", "long"), "Invalid stratum")
            n = row["denominator"]
            require(type(n) is int and n >= 0 and row["eligible"] is (n > 0), "Invalid denominator")
            require(set(row["scores"]) == set(ARMS) and set(row["delta"]) == set(PRIMARY), "Incomplete scores")
            for value in row["scores"].values():
                if not n:
                    require(value is None, "Unsupported score")
                    continue
                require(set(value) == set(FIELDS) and all(0 <= x <= 1 for x in value.values()), "Invalid metric")
                hits = n * value["recall"]
                require(math.isclose(hits, round(hits), abs_tol=1e-12) and round(hits) <= min(n, 10)
                        and value["hit_rate"] == float(hits > 0) == float(value["ndcg"] > 0), "Hit mismatch")
            for arm in PRIMARY:
                expected = None if not n else {
                    k: row["scores"]["combined"][k] - row["scores"][arm][k] for k in FIELDS}
                require(row["delta"][arm] == expected, "Incorrect paired difference")
        require(binding(rows) == evidence["row_hashes"][mode], "Listener record fingerprint mismatch")
        pairing = set()
        for arm in ARMS:
            proof = evidence["proof"]["protocols"][arm][mode]
            require(set(proof) == {"pairing", "order", "boundary"}
                    and all(re.fullmatch("[0-9a-f]{64}", v) for v in proof.values()), "Incomplete digest")
            pairing.add(proof["pairing"])
        require(len(pairing) == 1, "Cross-arm pairing mismatch")
    for repeat, novel in zip(*(evidence["listeners"][m] for m in MODES), strict=True):
        require(novel["denominator"] <= repeat["denominator"], "Novel support exceeds repeat")


def estimate(rows, arm, mode):
    # Mirror the registered random stream independently of the ranking implementation.
    reference = np.array([r["scores"][arm]["ndcg"] for r in rows])
    candidate = np.array([r["scores"]["combined"]["ndcg"] for r in rows])
    delta = candidate - reference
    base, effect = float(reference.mean()), float(delta.mean())
    rng = np.random.Generator(np.random.PCG64(42))
    draws = np.zeros(10000)
    for band in ("long", "short"):
        sample = delta[[r["band"] == band for r in rows]]
        if len(sample):
            for block in np.split(draws, 10):
                block += sample[rng.integers(len(sample), size=(1000, len(sample)))].sum(axis=1)
    limits = np.quantile(draws / len(rows), [.025, .05, .975])
    margin = min(.05 * base, .001 if mode == "novel" else .002)
    output = dict(listeners=len(rows), control_mean=base, candidate_mean=float(candidate.mean()),
                  difference=effect, relative_difference=effect / base if base else None,
                  ci95=[float(limits[0]), float(limits[2])], one_sided_95_lower=float(limits[1]),
                  noninferiority_margin=margin, noninferiority_pass=bool(limits[1] >= -margin),
                  minimum_gain_pass=effect >= max(.0005, .05 * base))
    if mode == "novel":
        exceedances = 0
        for _ in range(50):
            signs = rng.integers(0, 2, (2000, len(rows)), dtype=np.int8) * 2 - 1
            exceedances += int(np.count_nonzero(signs @ delta / len(rows) >= effect - 1e-15))
        output["permutation_one_sided_p"] = (exceedances + 1) / 100001
    return output


def recompute(evidence):
    check_records(evidence)
    paired = {arm: {} for arm in PRIMARY}
    warm = {mode: [r for r in evidence["listeners"][mode] if r["eligible"] and r["band"] != "cold"]
            for mode in MODES}
    for mode, rows in warm.items():
        require(len(rows) >= 100 and sum(r["denominator"] for r in rows) >= 100, "Insufficient support")
        for arm in ARMS:
            saved = evidence["result"]["metrics"][arm][mode]["warm"]
            require((saved["eligible_queries"], saved["eligible_positives"]) ==
                    (len(rows), sum(r["denominator"] for r in rows)), "Aggregate support mismatch")
            for field in FIELDS:
                mean = float(np.mean([r["scores"][arm][field] for r in rows]))
                require(mean == saved["metrics"]["10"][field], "Metric reconstruction failed")
        for arm in PRIMARY:
            paired[arm][mode] = estimate(rows, arm, mode)
    novel = {arm: paired[arm]["novel"] for arm in PRIMARY}
    raw = {arm: novel[arm]["permutation_one_sided_p"] for arm in PRIMARY}
    adjusted = {arm: min(1., max(2 * min(raw.values()), raw[arm])) for arm in PRIMARY}
    practical, passed = {}, {}
    for arm in PRIMARY:
        practical[arm] = all(
            np.mean([r["scores"]["combined"][metric] for r in warm["novel"]]) >
            np.mean([r["scores"][arm][metric] for r in warm["novel"]]) for metric in ("hit_rate", "recall"))
        passed[arm] = (practical[arm] and adjusted[arm] <= .05 and novel[arm]["minimum_gain_pass"]
                       and novel[arm]["ci95"][0] > 0
                       and all(x["noninferiority_pass"] for x in paired[arm].values()))
    decision = dict(holm=adjusted, practical=practical, passes=passed, quality=all(passed.values()))
    require(paired == evidence["result"]["paired"] and decision == evidence["result"]["decision"],
            "Independent decision mismatch")
    return paired, decision


def read_private(path, expected, anchor):
    for obj, mode in ((path.parent, 0o700), (path, 0o600)):
        info = obj.lstat()
        require(obj.resolve() == obj and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode,
                "Unprotected private evidence")
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Invalid evidence file")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        require(os.path.samestat(info, os.fstat(stream.fileno())), "Replaced evidence")
        data = stream.read()
    require(sha256(data).hexdigest() == expected, "Evidence fingerprint mismatch")
    evidence = json.loads(data)
    require(evidence["complete"] is True and evidence["anchor"] == anchor, "Wrong execution anchor")
    paired, decision = recompute(evidence)
    return evidence, paired, decision


def check_archive(evidence, anchors):
    proof = evidence["proof"]
    for arm, digest in anchors["combined_ranking_sha256"].items():
        require(proof["ordered"][arm] == digest, "Reference digest mismatch")
    require(proof["heads_256"] == anchors["heads_256"] and proof["h02_512"] == proof["combined_512"],
            "Head provenance mismatch")
    for mode in MODES:
        rows = evidence["listeners"][mode]
        for group, counts in anchors["denominators"]["frozen"][mode].items():
            selected = [r for r in rows if group == "all" or (r["band"] == "cold") == (group == "cold")]
            require([len(selected), sum(r["eligible"] for r in selected),
                     sum(r["denominator"] for r in selected)] == counts[:3], "Support drift")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence-sha", required=True)
    parser.add_argument("--manifest-sha", required=True)
    args = parser.parse_args()
    path = Path.home() / ".local/share/music_recommendation/phase06a/p06a5-d02-e01-v1/evidence.json"
    from .runner import verify
    from .public import public_aggregate
    from threadpoolctl import threadpool_limits
    _, manifest = verify(args.manifest_sha)
    with threadpool_limits(limits=1):
        evidence, _, _ = read_private(path, args.evidence_sha, args.manifest_sha)
    check_archive(evidence, manifest["anchors"])
    print(json.dumps(public_aggregate(evidence), allow_nan=False))
