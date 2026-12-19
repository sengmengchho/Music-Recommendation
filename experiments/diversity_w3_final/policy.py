"""Synthetic decision policy. No loaders, fitted models or live inputs."""
import math
import numpy as np

from experiments.diversity_w3.checks import ROUTES, bootstrap_fixture, require


def stability(draws, floor):
    x = np.asarray(draws, dtype=np.float64)
    require(x.shape == (10000,) and np.isfinite(x).all() and math.isfinite(floor),
            "invalid resamples")
    lo, lower, hi = np.quantile(x, [.025, .05, .975], method="linear")
    halves = [float(np.quantile(h, .05, method="linear")) for h in np.split(x, 2)]
    flags = []
    if lo == hi:
        flags.append("collapsed")
    if (halves[0] >= floor) != (halves[1] >= floor):
        flags.append("split_disagreement")
    return dict(halves=halves, ci=[float(lo), float(hi)], lower=float(lower), flags=flags)


def assess(pairs, route, positives, power="unverified"):
    """power is a predeclared fixture condition, never estimated from observed effects."""
    require(power in ("adequate", "underpowered", "unverified"), "invalid design status")
    require(type(positives) is int and positives >= 0, "invalid support")
    if min(len(pairs), positives) < 100:
        return dict(status="insufficient_support", advance=False, power=power)
    require(positives >= len(pairs), "inconsistent support")
    # Cross-check the locked estimator with an explicit replay of its synthetic RNG stream.
    result = bootstrap_fixture(pairs, route)
    delta = np.array([y-x for _, x, y in pairs], dtype=np.float64)
    generator = np.random.Generator(np.random.PCG64(42))
    draws = np.zeros(10000)
    for band in ("long", "short"):
        g = delta[[b == band for b, _, _ in pairs]]
        if len(g):
            for offset in range(0, 10000, 1000):
                ids = generator.integers(len(g), size=(1000, len(g)))
                draws[offset:offset+1000] += g[ids].sum(axis=1)
    floor = -min(.05 * result["reference"], ROUTES[route][2])
    audit = stability(draws / len(pairs), floor)
    status = "inconclusive" if audit["flags"] else ("pass" if audit["lower"] >= floor else "fail")
    require(result["floor"] == floor and result["ci"] == audit["ci"]
            and result["lower"] == audit["lower"] and result["status"] == status, "policy drift")
    return dict(**result, halves=audit["halves"], flags=audit["flags"], power=power,
                advance=(status == "pass" and power == "adequate"))
