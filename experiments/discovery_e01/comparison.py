"""Same reference-first gate as D02, retaining source counts before heads are released."""
from experiments.discovery_d02.comparison import (
    PROTOCOLS, REFERENCES, candidate_policy, denominators, head_hashes, ordered_hash,
    pairing_key, rank_arm, require_paired, retrieve, support, verify_references,
)
from .evidence import attribution


def evaluate(records, sources, policy, spec, anchors):
    expected = [pairing_key(*record) for record in records]
    require_paired(expected, expected)
    queries = [q for _, q in records]
    for mode in PROTOCOLS:
        support(queries, mode, (100, 100))
    counts = denominators(records)
    if any(counts != anchors["denominators"][arm] for arm in REFERENCES):
        raise ValueError("Reference support mismatch")
    size = len(policy.popularity_order)
    fusion = candidate_policy(spec["candidate"])
    small, large = retrieve(records, sources, size)
    rows, evidence = {}, {}
    for arm in REFERENCES:
        groups = large if arm == "h02" else small
        rows[arm], evidence[arm] = rank_arm(arm, records, groups, policy, fusion, sources[2], expected)
    narrow_hash = head_hashes(small)
    verify_references(anchors, rows, narrow_hash, counts)
    wide_hash = head_hashes(large)
    reach = {"256": attribution(records, small), "512": attribution(records, large)}
    del small, large, groups
    _, candidate = retrieve(records, sources, size, candidate=True)
    candidate_hash = head_hashes(candidate)
    if candidate_hash != wide_hash:
        raise ValueError("Prospective 512 head or union mismatch")
    if attribution(records, candidate) != reach["512"]:
        raise ValueError("Source attribution changed")
    rows["combined"], evidence["combined"] = rank_arm(
        "combined", records, candidate, policy, fusion, sources[2], expected)
    return rows, reach, dict(protocols=evidence, ordered={arm: ordered_hash(v) for arm, v in rows.items()},
                      heads_256=narrow_hash, h02_512=wide_hash, combined_512=candidate_hash)
