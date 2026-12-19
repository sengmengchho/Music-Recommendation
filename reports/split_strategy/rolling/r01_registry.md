# R01 · Rolling experiment registry v1

**Record R01-GLOBAL-01 · 2026-12-19 · Design only · Owner review pending**

Authority is the [S01 rolling-design section](../personalized_experiment_authorization.md) and the owner's R01 instructions. This document records the existing design after the original synthetic checks and before the package verification rerun. It does not retrospectively preregister past results. No real rolling experiment has begun. A reviewed execution lock and separate owner approval are mandatory before private access.

## Scope and dates

| ID | Training ends before A | Validation starts A | Suffix starts B | End C, exclusive |
|---|---|---|---|---|
| W1 | 2026-09-22 | 2026-09-22 | 2026-10-06 | 2026-10-20 |
| W2 | 2026-10-06 | 2026-10-06 | 2026-10-20 | 2026-11-03 |
| W3-roll | 2026-10-20 | 2026-10-20 | 2026-11-03 | 2026-11-17 |

UTC midnight, equal seconds grouped. Each listener's history, every donor and the entire catalog freeze strictly before A for both subsequent periods. No minimum history filter. All three windows are required for the proposed joint analysis. W3-roll is separate from the blocked diversity task. Original splits, experiment families and deployment choices stay frozen.

## Registered decisions

| Element | Specification |
|---|---|
| Population | Active listeners in each segment. Separate cold and unsupported queries. Warm comparisons use identical eligible listener IDs, binary relevance, catalog and masks. |
| Arms and deterministic tie order | Distinct-listener popularity, content cosine, Item-KNN 20, ALS 32 factors, adaptive_10000_minmax Hybrid 256. Keep the [five recipes](../../rolling_strategy/evaluation_plan.md) fixed. No tuning or fitted-state reuse. |
| Validation | Highest unrounded warm repeat-allowed NDCG@10 within each origin. Resolve equal values in arm order. Record this shadow choice before any suffix release. No validation history refresh. |
| Primary family | One directional superiority contrast, local Hybrid minus local ALS, warm repeat-allowed suffix NDCG@10. Other arm contrasts descriptive. Do not select the best window. |
| Floors | ≥100 paired eligible listeners and ≥100 unique positive pairs per required protocol, origin and segment. No cross-window rescue. No cold-item retrieval claim. |
| Measures | Precision, Recall, NDCG, MAP, Hit Rate at 5, 10 and 20. Report availability, native and fallback support, catalog coverage, tail share and known artist-credit diversity separately. |
| Inference | Equal listener weights across repeated suffix observations. First eligible origin strata. PCG64 seed 42, 10,000 cluster bootstrap draws and 100,000 one-sided paired sign flips. Holm 0.05. See the [full plan](../../rolling_strategy/evaluation_plan.md) for interval and stability rules. |
| Screen | At least 0.0005 absolute and 5% relative gain, absolute only at zero, positive paired 95% lower endpoint and adjusted p ≤0.05. Both protocol one-sided 95% lower bounds must exceed minus the smaller of 5% of reference and 0.002 repeat or 0.001 novel. At zero require nonnegative lower bound. No power or deployment claim. |
| Future resource stops | One CPU and one worker. 3,600 seconds wall, 3,300 CPU, RSS ≤min(2 GiB, half launch availability), ≥4 GiB available at launch, ≤2 GiB private footprint, ≥8 GiB free per backing volume, zero new swap-out. No automatic retries. |
| Privacy | Synthetic fixtures and public summaries only in R01. Future row evidence requires owner-only WSL storage, isolated descriptors, aggregate suppression and separate authorization. |

## SHA-256 evidence

These pins cover the [protocol](r01_protocol.md), supporting contracts, source evidence and test harness. The [verification receipt](r01_verification.md) records the registry digest separately to avoid circular hashes. Any substantive revision requires a new version, change record and owner review.

| Project file | SHA-256 |
|---|---|
| [reports/split_strategy/rolling/r01_protocol.md](r01_protocol.md) | `aece015ad7ce0beb68daa6dda5e12eb7a93afaec142d35daa92a9d483d09dbe2` |
| [reports/rolling_strategy/r01_manifest.json](../../rolling_strategy/r01_manifest.json) | `383e43c5f3773dab2109aba2c4048ed767c1ba232a4531be1985391015bc26a4` |
| [reports/split_strategy/personalized_experiment_authorization.md](../personalized_experiment_authorization.md) | `96b6b8e6884c98662aff8d0e236e8e7de15a1a7e58d29069283b0b29b4f920b4` |
| [reports/split_strategy/split_feasibility_results.json](../split_feasibility_results.json) | `fc60bf6c3d471acb3814de1a6c7a838e070a61c97c408504be85f1d01b2dd507` |
| [reports/split_strategy/split_feasibility_registry.md](../split_feasibility_registry.md) | `7017649f29f94c4649083047d07ad55bd8eb43e667346816fee68b1d36425aac` |
| [reports/phase06a/evaluation_plan.md](../../phase06a/evaluation_plan.md) | `fc2db7aeec6114fda0e45ef4cb300de7985a7e7148b4545021369b66e24e5747` |
| [reports/rolling_strategy/feature_engineering_contract.md](../../rolling_strategy/feature_engineering_contract.md) | `cfbc8fe6f4419f75b14cba0be903a1d3481ad33256f6fd4cd2e1f690ac5aaf4d` |
| [reports/rolling_strategy/evaluation_plan.md](../../rolling_strategy/evaluation_plan.md) | `af6d7b4d56cb23b21f6563e8c59ec053675da874394590052fc9cf69e554e67b` |
| [reports/rolling_strategy/temporal_leakage_safeguards.md](../../rolling_strategy/temporal_leakage_safeguards.md) | `b94d2dda36b74bef87951d0286945953a339bc736e3c62beb46594c4914307c3` |
| [reports/rolling_strategy/resource_estimates.md](../../rolling_strategy/resource_estimates.md) | `482df8011d8ba770c68ab26a88a7564c15210e501c15ccd128780a24d87c68c7` |
| [experiments/rolling_r01/contract.py](../../../experiments/rolling_r01/contract.py) | `6c1a64c1559f2db6d7907c3db7788add5ab6bae4c4a9b76faf5e657a3f96ff0c` |
| [experiments/rolling_r01/test_contract.py](../../../experiments/rolling_r01/test_contract.py) | `01575f2e89da3c0f61521af65168ed0209d9cdc0e14cfb99742a6747046d7b61` |
| [experiments/discovery_d02/isolation.py](../../../experiments/discovery_d02/isolation.py) | `6f3a7b6448a404ab7e784d3c74667909812d13d57a5084f3ada6a10a6754c22c` |
| [requirements.lock](../../../requirements.lock) | `430a67c426a606fc2c08d5956513de7cc841d851dd4bd0010f662a13ea9a2d8c` |
