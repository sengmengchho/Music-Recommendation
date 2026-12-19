# P06A4-H02 serving benchmark authorization request

The 512-head arm passed the preliminary validation quality gate with provisional Holm status. Request separate owner authorization to compare the frozen 256 policy and the unchanged 512 candidate on a pinned, identical sequence of authorized non-test requests. No new ranking experiments, test access, configuration changes, model fitting, deployment or H03/H04 are authorized by this proposal.

## Proposed workload and ceilings

| Scenario, symmetric by arm | Requests per arm |
| --- | ---: |
| Warm uncached, sequential | 5 restarts × 1,000 timed requests |
| Warm cache hit, sequential | 5 restarts × 1,000 timed requests |
| Cold cache hit, sequential | 5 restarts × 1,000 timed requests |
| Warm uncached, concurrency 2 | 5 restarts × 1,000 timed requests |
| Warm uncached, concurrency 4 | 5 restarts × 1,000 timed requests |
| Cold startup plus initial uncached request | 30 independent fresh processes |

The proposed total is 50,000 steady-state requests and 60 first-cold observations, excluding fixed warmup. One arm runs at a time. Use one loaded model service per arm with fixed concurrency and one BLAS/OpenMP thread. At a planning assumption of 0.20–0.35 seconds per steady-state request and roughly 12 seconds per fresh startup, the serial-equivalent run would take about 3–5 hours, including cold startup but before substantial setup delays. This is an estimate, not a measured service cost. Plan for 0.8–1.5 GiB peak process-tree RSS, with concurrency still unverified. Proposed hard limits are 6 hours total, lower of 2 GiB RSS or half launch-time available WSL memory, 1 GiB owner-only scratch, at least 8 GiB free on both WSL and the actual Windows hosting volume, and no new swap-out. Stop on an integrity, resource or workload-matching failure and return the partial evidence. [Prior load evidence](../experiment_results.md)

Record CPU model, logical cores, affinity and thread settings, WSL/kernel, Python, BLAS, Arrow and dependency versions, artifact hashes, available memory, cache state and request ordering per arm. Pin warmup and request mix before execution. Report mean, empirical p50/p95/p99 using the same quantile estimator for the well-sampled workloads, throughput, failures, peak and steady process-tree RSS and cache/artifact bytes. For 30 first-cold observations report mean, p50, descriptive p95 and sample counts. Leave first-cold p99 unverified. Keep raw per-request timings private.

Under the [accepted comparative resource guardrail](evaluation_plan.md#proposed-acceptance-margins), the quality-improving candidate may add up to 10% to both uncached p95 and peak RSS on the shared workload. Report the paired workload and resource comparison before any advancement. If either ceiling is exceeded, retain the frozen 256 deployment and bring the quality/resource trade-off back to the owner. A passing benchmark would supply serving evidence only. Any deployment selection, release or promotion needs separate owner authorization.

[H02 results](hybrid_h02_head_expansion.md) · [Accepted benchmark protocol](evaluation_plan.md#cpu-measurement-protocol)
