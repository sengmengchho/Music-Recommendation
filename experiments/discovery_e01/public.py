import re
from .verify import MODES, PRIMARY

KS = (5, 10, 20)


def public_aggregate(payload):
    """Release only aggregate fields. Fail closed on identifiers and unexpected record structures."""
    allowed = {"metrics", "paired", "decision", "owner_tradeoff_review", "deployment_authorized",
               "source_attribution", "rank_changes"}
    result = payload["result"]
    if set(result) != allowed:
        raise ValueError("Unexpected aggregate schema")
    forbidden = {"token", "position", "band", "scores", "history", "user_id", "listener_id", "records",
                 "pairing", "proof", "order", "boundary", "row_hashes"}
    def inspect(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in forbidden or not re.fullmatch(r"[a-z_0-9]{1,48}", key) or re.search("[0-9a-f]{32}", key):
                    raise ValueError("Private aggregate key")
                inspect(item)
        elif isinstance(value, list):
            if len(value) != 2 or not all(isinstance(x, (float, int)) for x in value):
                raise ValueError("Unexpected aggregate sequence")
        elif value is not None and not isinstance(value, (bool, int, float)):
            raise ValueError("Unexpected aggregate value")
    for key in allowed - {"owner_tradeoff_review"}:
        inspect(result[key])
    for arm, mode, group, k, metric in result["owner_tradeoff_review"]:
        if (arm not in PRIMARY or mode not in MODES or group not in {"all", "warm", "cold", "short", "long"}
                or k not in KS or metric not in {"catalog_coverage", "long_tail_share",
                    "distinct_artist_credits_per_list", "same_credit_pair_share", "queries_with_fill",
                    "entirely_fill_queries", "fill_positions"}):
            raise ValueError("Unknown aggregate flag")
    return result
