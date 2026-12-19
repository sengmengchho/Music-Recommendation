# P06A4-H03 serving benchmark authorization request

H03 passed its preliminary validation quality gate with provisional Holm. Request separate owner approval for a serving-only comparison of frozen min-max **at 256 heads** with the exact experimental RRF60 **at 256 heads**. Preserve all original sources, weights, thresholds and fallback. Both the repeat and novel long-tail losses remain decision evidence. H02's 512-head candidate is outside this comparison.

Use only authorized non-test training/synthetic fixtures. Propose the verified H02 serving workload recipe, using the same 16 deterministic warm training fixtures and synthetic cold fixture, alternating repeat and novel requests, one K=20 output, 32 warmup requests per steady restart and cache capped at 32 serialized rankings. Use the same alternation of arm order and reset cache and process state on each restart. Bind exact request sequence hashes and policy-specific fingerprints in the immutable benchmark registry before timing. The proposed comparison isolates fusion cost while scoring and retrieval stay fixed at 256. A similar uncached cost is the planning hypothesis. Use one fresh service per restart, one BLAS/OpenMP and Arrow thread, and no shared scored heads for uncached workloads. Obtain independent bounded preflight review.

| Proposed workload per arm | Measured requests |
| --- | ---: |
| Warm uncached sequential | 5 × 1,000 |
| Warm cache-hit sequential | 5 × 1,000 |
| Cold cache-hit sequential | 5 × 1,000 |
| Warm uncached concurrency 2 | 5 × 1,000 |
| Warm uncached concurrency 4 | 5 × 1,000 |
| Fresh cold service, first uncached request | 30 |

There are 50,000 steady-state requests and 60 fresh-cold observations total. Separate launch-to-ready, model-load and first-request latency. Report descriptive cold p95 and leave cold p99 unverified. H02's 110 starts and 85.5-minute full run already include model loads. At the observed roughly 12–13 seconds per load, about 22–24 minutes of that baseline are attributable to loads. Allowing about 5–35 additional minutes for H03 overhead or run variation gives a 1.5–2 hour planning range. H02's ~930 MiB peak informs an unmeasured 0.8–1.5 GiB RSS estimate. H03 serving performance is unverified. Proposed ceilings are 6 hours, lower of 2 GiB process-tree RSS or half available WSL memory, 1 GiB private scratch, at least 8 GiB free on WSL and its actual Windows VHD volume, and zero new swap-out. Record CPU, pinned dependencies and workload drift.

Apply the accepted +10% p95 margin for each warm uncached workload and protocol using median restart p95, and +10% maximum restart peak RSS for each workload and fresh-cold observations. Cache-hit latency is descriptive. Report the restart p95 range and interquartile range as variability. A failure stops advancement and returns the quality/resource trade-off to the owner. A pass supplies comparative development evidence for owner review and leaves deployment selection to a separate decision. A benchmark pass would supply bounded development evidence. No production promotion, H04, quality replays or test access is authorized by this request.

[Accepted benchmark protocol](evaluation_plan.md#cpu-measurement-protocol) · [H02 serving reference](hybrid_h02_serving_benchmark.md) · [H03 validation](hybrid_h03_rank_fusion.md)
