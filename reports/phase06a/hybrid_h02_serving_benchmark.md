# P06A4-H02 serving benchmark

**Outcome** — The unchanged experimental 512-head arm passed the registered conjunctive serving resource guardrails. 0 of 12 comparisons exceeded their relative budget. The Frozen Hybrid remains deployed at 256. Both arms completed every requested workload with policy-specific output hashes verified for every response. There were 50,000 timed steady-state requests plus 60 independent first-cold requests. The benchmark scored training-fixture requests only, with no quality re-evaluation.

The largest uncached p95 increase was **+2.01%** (warm_uncached_seq, novel). The largest peak-RSS increase was **+0.04%** (warm_cache_hit_seq). H02's warm repeat preliminary quality gain remains +8.89% on validation, with provisional Holm status and an interval whose lower end is below the registered minimum gain. The adverse long-tail and artist-credit outcomes remain recorded. Serving and validation address separate questions. [H02 validation evidence](hybrid_h02_head_expansion.md)

## Registered guardrails

| Scenario | Protocol | Guardrail metric | 256 | 512 | Δ | Result |
| --- | --- | --- | --- | --- | --- | --- |
| warm_uncached_seq | both | max_restart_peak_tree_rss_kib | 774,868.0000 | 774,708.0000 | -0.02% | Pass |
| warm_uncached_seq | repeat_allowed | median_restart_p95_ms | 157.7731 | 156.1091 | -1.05% | Pass |
| warm_uncached_seq | novel | median_restart_p95_ms | 152.8561 | 155.9334 | +2.01% | Pass |
| warm_cache_hit_seq | both | max_restart_peak_tree_rss_kib | 774,564.0000 | 774,856.0000 | +0.04% | Pass |
| cold_cache_hit_seq | both | max_restart_peak_tree_rss_kib | 774,872.0000 | 774,952.0000 | +0.01% | Pass |
| warm_uncached_c2 | both | max_restart_peak_tree_rss_kib | 841,972.0000 | 842,040.0000 | +0.01% | Pass |
| warm_uncached_c2 | repeat_allowed | median_restart_p95_ms | 194.2684 | 192.0355 | -1.15% | Pass |
| warm_uncached_c2 | novel | median_restart_p95_ms | 192.9314 | 191.7674 | -0.60% | Pass |
| warm_uncached_c4 | both | max_restart_peak_tree_rss_kib | 951,552.0000 | 946,156.0000 | -0.57% | Pass |
| warm_uncached_c4 | repeat_allowed | median_restart_p95_ms | 246.7006 | 248.3427 | +0.67% | Pass |
| warm_uncached_c4 | novel | median_restart_p95_ms | 243.7409 | 244.9382 | +0.49% | Pass |
| cold_start | both | max_restart_peak_tree_rss_kib | 774,904.0000 | 774,904.0000 | +0.00% | Pass |

Latency compares the median of five restart p95 estimates within each warm uncached concurrency/protocol. Peak process-tree RSS compares the maximum restart peak within each scenario, including fresh cold. Each comparison requires 512 ≤ 1.10 × 256. The run used a coordinator and at most one loaded service process. Tree RSS uses the larger of measured tree samples and the conservative sum of service high-water and coordinator peak for that restart. This avoids missing brief allocations between polls and may overstate simultaneous RSS. Cache-only runs that finish between polls use service boundary RSS plus the coordinator sample. The coordinator used a 120 ms poll timeout, with measurement markers waking it earlier. OS scheduling can delay a sample. Per-restart RSS values and dispersion are available under `results[scenario][head][restart]` in `peak_tree_rss_kib`, `steady_tree_rss_median_kib`, `steady_tree_rss_mean_kib`, `measurement_rss_samples` and `steady_rss_source`. The cold peak of 774,904 KiB was reached independently at observation 2 for 256 and observation 18 for 512. [Registered method](hybrid_h02_serving_benchmark_registry.md)

## Protocol latency

| Scenario / head | Protocol | Requests | Mean ms | p50 ms | p95 ms | p99 ms | Restart p95 range ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| warm_uncached_seq / 256 | repeat_allowed | 2,500 | 139.0146 | 135.0824 | 157.7731 | 177.5359 | 147.9882–165.1638 |
| warm_uncached_seq / 256 | novel | 2,500 | 119.5064 | 125.6019 | 152.8561 | 173.2746 | 144.1888–225.3733 |
| warm_uncached_seq / 512 | repeat_allowed | 2,500 | 139.3002 | 136.7452 | 156.1091 | 170.5113 | 145.6125–159.5894 |
| warm_uncached_seq / 512 | novel | 2,500 | 122.5770 | 127.2888 | 155.9334 | 164.8426 | 140.3488–263.3005 |
| warm_cache_hit_seq / 256 | repeat_allowed | 2,500 | 0.0004 | 0.0003 | 0.0005 | 0.0007 | 0.0004–0.0007 |
| warm_cache_hit_seq / 256 | novel | 2,500 | 0.0004 | 0.0003 | 0.0004 | 0.0007 | 0.0004–0.0006 |
| warm_cache_hit_seq / 512 | repeat_allowed | 2,500 | 0.0003 | 0.0003 | 0.0004 | 0.0005 | 0.0004–0.0007 |
| warm_cache_hit_seq / 512 | novel | 2,500 | 0.0003 | 0.0003 | 0.0004 | 0.0006 | 0.0004–0.0006 |
| cold_cache_hit_seq / 256 | repeat_allowed | 2,500 | 0.0005 | 0.0003 | 0.0007 | 0.0009 | 0.0004–0.0008 |
| cold_cache_hit_seq / 256 | novel | 2,500 | 0.0004 | 0.0003 | 0.0006 | 0.0009 | 0.0004–0.0008 |
| cold_cache_hit_seq / 512 | repeat_allowed | 2,500 | 0.0003 | 0.0003 | 0.0003 | 0.0006 | 0.0003–0.0006 |
| cold_cache_hit_seq / 512 | novel | 2,500 | 0.0003 | 0.0003 | 0.0004 | 0.0007 | 0.0003–0.0006 |
| warm_uncached_c2 / 256 | repeat_allowed | 2,500 | 172.8851 | 172.0870 | 194.2684 | 209.8024 | 194.1866–198.9243 |
| warm_uncached_c2 / 256 | novel | 2,500 | 150.9847 | 159.7020 | 192.9314 | 207.7507 | 191.3127–196.9158 |
| warm_uncached_c2 / 512 | repeat_allowed | 2,500 | 173.1887 | 173.0022 | 192.0355 | 209.2412 | 188.6131–201.2508 |
| warm_uncached_c2 / 512 | novel | 2,500 | 151.7528 | 159.5183 | 191.7674 | 204.1354 | 187.7616–197.8077 |
| warm_uncached_c4 / 256 | repeat_allowed | 2,500 | 221.5885 | 222.2153 | 246.7006 | 258.6669 | 240.4681–249.4442 |
| warm_uncached_c4 / 256 | novel | 2,500 | 196.0167 | 203.5067 | 243.7409 | 256.2168 | 239.2723–245.4435 |
| warm_uncached_c4 / 512 | repeat_allowed | 2,500 | 224.2803 | 222.7316 | 248.3427 | 270.0076 | 239.2658–263.6466 |
| warm_uncached_c4 / 512 | novel | 2,500 | 197.3572 | 202.6254 | 244.9382 | 274.5817 | 241.2638–254.7043 |

Values are medians of five per-restart means and linear percentile estimates. Ranges show min and max of the restart-specific p95 estimates. Each timed request used one protocol. Per-protocol throughput contributions both use the same mixed workload wall time. They are recorded as `results[scenario][head][restart].latency[protocol].throughput_contribution_per_second` in the [aggregate JSON](hybrid_h02_serving_benchmark_results.json).

## Service and cache resources

| Scenario / head | Throughput req/s | Peak tree RSS KiB | Median steady RSS KiB | Median load ms | Hits / misses | Cache payload bytes | Errors / incomplete |
| --- | --- | --- | --- | --- | --- | --- | --- |
| warm_uncached_seq / 256 | 7.7347 | 774,868 | 750,588.0000 | 12,987.5102 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_seq / 512 | 7.7098 | 774,708 | 750,428.0000 | 13,149.2775 | 0 / 5,000 | 0 | 0 / 0 |
| warm_cache_hit_seq / 256 | 536,502.2734 | 774,564 | 750,308.0000 | 13,083.3569 | 5,000 / 0 | 2,816 | 0 / 0 |
| warm_cache_hit_seq / 512 | 602,765.1247 | 774,856 | 750,276.0000 | 12,968.9065 | 5,000 / 0 | 2,816 | 0 / 0 |
| cold_cache_hit_seq / 256 | 414,693.2452 | 774,872 | 749,456.0000 | 12,717.7072 | 5,000 / 0 | 176 | 0 / 0 |
| cold_cache_hit_seq / 512 | 575,301.1702 | 774,952 | 749,500.0000 | 12,682.9166 | 5,000 / 0 | 176 | 0 / 0 |
| warm_uncached_c2 / 256 | 11.4961 | 841,972 | 841,832.0000 | 12,775.7439 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_c2 / 512 | 11.4783 | 842,040 | 841,748.0000 | 12,602.7949 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_c4 / 256 | 17.5705 | 951,552 | 941,820.0000 | 12,530.7018 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_c4 / 512 | 17.3823 | 946,156 | 930,224.0000 | 12,994.2199 | 0 / 5,000 | 0 | 0 / 0 |

Throughput is the median across restarts counting all completed requests in the mixed-protocol measured workload window. Cache byte values report peak response payload per restart, with shallow container bytes separately in JSON. Cache-hit timings are in-process final-ranking responses. All uncached timings cover raw scoring, retrieval, fusion, ranking and response serialization. They do not include network or UI transport. Sub-microsecond cache-hit estimates are close to timer and local dispatch overhead, so treat them as descriptive. Layout and timings apply to this WSL host.

## Fresh cold with no warmup

| Head | Metric | Observations | Mean ms | p50 ms | Descriptive p95 ms |
| --- | --- | --- | --- | --- | --- |
| 256 | launch_to_ready_ms | 30 | 19,942.1983 | 19,741.3713 | 21,280.6320 |
| 256 | load_ms | 30 | 12,818.4229 | 12,682.9992 | 13,929.5288 |
| 256 | pooled_first_request_ms | 30 | 6.1737 | 5.7945 | 7.7511 |
| 256 | repeat_allowed | 15 | 5.8255 | 5.6079 | 6.7225 |
| 256 | novel | 15 | 6.5219 | 6.0688 | 8.7552 |
| 512 | launch_to_ready_ms | 30 | 19,881.6608 | 19,727.0096 | 21,153.4990 |
| 512 | load_ms | 30 | 12,814.1741 | 12,600.1957 | 13,908.5282 |
| 512 | pooled_first_request_ms | 30 | 5.8689 | 5.6786 | 6.8044 |
| 512 | repeat_allowed | 15 | 5.9350 | 5.6661 | 7.1446 |
| 512 | novel | 15 | 5.8027 | 5.6912 | 6.4690 |

Launch-to-ready includes process and interpreter startup as well as model loading and setup. Model load timing isolates service input/scorer setup. First request timing starts only after readiness. Processes were fresh and the operating-system page cache was left in its normal state. Fifteen first requests for each protocol per arm provide descriptive subgroup tails only. First-cold p99 is unverified.

## Evidence and outcome

Batch wall time was **5,130.440 s**. Actual peak retained scratch after the aggregate was 1,429,131 bytes. Identical pinned inference dependencies total 350,508,631 bytes. Swap-out increase was 0 pages. Launch available WSL memory was 7,272,001,536 bytes, so the 2,147,483,648-byte bound was lower than half the available memory. Launch free space was 1,018,461,339,648 bytes in WSL and 29,488,521,216 bytes on the verified Windows VHD host. Environment was WSL 6.6.114.1-microsoft-standard-WSL2, Python 3.12.9, AMD Ryzen 7 6800HS with Radeon Graphics, 16 logical CPUs, NumPy 2.5.5, Arrow 26.0.1; effective BLAS/OpenMP pools and CPU affinity are in the aggregate. Results are limited to this host, the registered fixture set, both frozen ranking policies and the measured in-process concurrency scenarios.

A passing comparative benchmark supplies bounded serving evidence. Deployment promotion still requires separate authorization.

[Independent review and commands](hybrid_h02_serving_benchmark_review.md)
