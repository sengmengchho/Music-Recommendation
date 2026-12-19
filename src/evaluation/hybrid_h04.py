"""H04 policy selection and the finalized three-hypothesis family."""
import numpy as np

from src.evaluation.hybrid_h02 import paired_statistics
from src.models.hybrid import Fusion


def novel_fusion(frozen, spec):
    if (frozen.normalizer, frozen.short_history_max, frozen.short_weights, frozen.weights) != (
        "minmax", 10000, (.1, .4, .1, .4), (.1, .2, .4, .3)
    ) or (spec["short_weights"], spec["long_weights"], spec["history_threshold"]) != (
        [.1, .4, .2, .3], [.1, .2, .5, .2], 10000
    ):
        raise ValueError("Frozen or candidate policy differs from the registered weight transfer")
    return Fusion(frozen.normalizer, spec["long_weights"], spec["short_weights"], frozen.short_history_max)


def score_policy(frozen, novel, candidate, protocol):
    return novel if candidate and protocol == "novel" else frozen


def assert_repeat_parity(reference, candidate):
    if reference.native_count != candidate.native_count or not np.array_equal(reference.items, candidate.items):
        raise ValueError("H04 repeat IDs, ordering or fallback boundary changed")


def endpoint_statistics(before, after, bands, config, protocol):
    # The pinned repeat-primary estimator uses the registered permutation stream.
    # H04 moves that procedure to novel and applies the novel NI margin.
    result = paired_statistics(before, after, bands, config,
                               "repeat_allowed" if protocol == "novel" else "novel")
    margin = min(.05 * result["control_mean"], .001 if protocol == "novel" else .002)
    result.update(noninferiority_margin=margin,
                  noninferiority_pass=bool(result["one_sided_95_lower"] >= -margin))
    result.pop("holm_provisional_p", None)
    return result


def final_holm(h02, h03, h04):
    raw = {"H02": h02, "H03": h03, "H04": h04}
    if any(not 0 <= p <= 1 for p in raw.values()):
        raise ValueError("Invalid family p-value")
    adjusted, previous = {}, 0.
    for index, key in enumerate(sorted(raw, key=raw.get)):
        previous = max(previous, min(1., (3 - index) * raw[key]))
        adjusted[key] = previous
    return {"status": "final", "raw": raw, "adjusted": adjusted}
