# P06A4-H03 serving benchmark

**Outcome** — RRF60 at 256 passed the registered serving gate. **12/12** comparisons passed. Both arms completed all 50,000 steady requests and 60 fresh-process first requests with zero errors or incomplete requests. The 110 workers verified policy-specific outputs and matched the preserved H02 request and warmup hashes. Deployment stays at 256-head min-max.

The largest uncached p95 change was **+1.90%** in warm_uncached_seq / novel. The largest relative peak tree RSS change was **+0.98%** in warm_uncached_c4. H03's prior repeat validation gain of 20.32%, provisional Holm, confidence-interval qualifications, and adverse long-tail and catalog coverage results remain decision evidence. Serving does not resolve those quality trade-offs. [H03 validation](hybrid_h03_rank_fusion.md)

## Registered guardrails

| Scenario | Protocol | Guardrail | Min-max 256 | RRF60 256 | Relative change | Result |
| --- | --- | --- | --- | --- | --- | --- |
| warm_uncached_seq | both | max_restart_peak_tree_rss_kib | 775,260.0000 | 775,168.0000 | -0.01% | Pass |
| warm_uncached_seq | repeat_allowed | median_restart_p95_ms | 155.0922 | 150.3194 | -3.08% | Pass |
| warm_uncached_seq | novel | median_restart_p95_ms | 149.1520 | 151.9810 | +1.90% | Pass |
| warm_cache_hit_seq | both | max_restart_peak_tree_rss_kib | 775,028.0000 | 775,012.0000 | -0.00% | Pass |
| cold_cache_hit_seq | both | max_restart_peak_tree_rss_kib | 774,960.0000 | 775,052.0000 | +0.01% | Pass |
| warm_uncached_c2 | both | max_restart_peak_tree_rss_kib | 842,632.0000 | 842,520.0000 | -0.01% | Pass |
| warm_uncached_c2 | repeat_allowed | median_restart_p95_ms | 196.6147 | 198.4619 | +0.94% | Pass |
| warm_uncached_c2 | novel | median_restart_p95_ms | 196.0181 | 195.3430 | -0.34% | Pass |
| warm_uncached_c4 | both | max_restart_peak_tree_rss_kib | 942,448.0000 | 951,656.0000 | +0.98% | Pass |
| warm_uncached_c4 | repeat_allowed | median_restart_p95_ms | 248.7490 | 240.6181 | -3.27% | Pass |
| warm_uncached_c4 | novel | median_restart_p95_ms | 242.5027 | 240.5467 | -0.81% | Pass |
| cold_start | both | max_restart_peak_tree_rss_kib | 775,180.0000 | 775,288.0000 | +0.01% | Pass |

Each of six latency comparisons uses median restart uncached p95 for the same scenario and protocol. Each of six memory comparisons uses maximum restart peak RSS for the same scenario, including fresh cold. The bound is candidate ≤ 110% of control for all comparisons. [Registered method](hybrid_h03_serving_benchmark_registry.md)

## Latency by protocol

| Workload / arm | Protocol | Requests | Mean ms | p50 ms | p95 ms | p99 ms | Restart p95 min–max ms | Restart p95 Q1–Q3 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| warm_uncached_seq / minmax256 | repeat_allowed | 2,500 | 136.6434 | 134.2754 | 155.0922 | 174.0731 | 144.2010–164.8490 | 154.4823–158.0080 |
| warm_uncached_seq / minmax256 | novel | 2,500 | 116.3219 | 121.4759 | 149.1520 | 163.7042 | 138.4265–154.8366 | 146.1692–150.8395 |
| warm_uncached_seq / rrf60_256 | repeat_allowed | 2,500 | 131.9826 | 130.1376 | 150.3194 | 175.2211 | 144.0764–160.3943 | 147.4732–160.2443 |
| warm_uncached_seq / rrf60_256 | novel | 2,500 | 116.6725 | 120.5503 | 151.9810 | 178.4602 | 141.5293–255.2731 | 151.0227–253.5618 |
| warm_cache_hit_seq / minmax256 | repeat_allowed | 2,500 | 0.0005 | 0.0004 | 0.0007 | 0.0008 | 0.0004–0.0009 | 0.0004–0.0007 |
| warm_cache_hit_seq / minmax256 | novel | 2,500 | 0.0005 | 0.0004 | 0.0007 | 0.0008 | 0.0004–0.0009 | 0.0004–0.0007 |
| warm_cache_hit_seq / rrf60_256 | repeat_allowed | 2,500 | 0.0003 | 0.0003 | 0.0004 | 0.0006 | 0.0004–0.0007 | 0.0004–0.0005 |
| warm_cache_hit_seq / rrf60_256 | novel | 2,500 | 0.0003 | 0.0003 | 0.0004 | 0.0005 | 0.0004–0.0007 | 0.0004–0.0005 |
| cold_cache_hit_seq / minmax256 | repeat_allowed | 2,500 | 0.0003 | 0.0003 | 0.0005 | 0.0006 | 0.0003–0.0006 | 0.0004–0.0006 |
| cold_cache_hit_seq / minmax256 | novel | 2,500 | 0.0003 | 0.0003 | 0.0005 | 0.0007 | 0.0003–0.0006 | 0.0004–0.0006 |
| cold_cache_hit_seq / rrf60_256 | repeat_allowed | 2,500 | 0.0003 | 0.0003 | 0.0006 | 0.0006 | 0.0003–0.0007 | 0.0005–0.0006 |
| cold_cache_hit_seq / rrf60_256 | novel | 2,500 | 0.0003 | 0.0003 | 0.0006 | 0.0006 | 0.0003–0.0006 | 0.0005–0.0006 |
| warm_uncached_c2 / minmax256 | repeat_allowed | 2,500 | 169.7305 | 169.1693 | 196.6147 | 213.5178 | 191.3218–234.3132 | 192.0657–200.6892 |
| warm_uncached_c2 / minmax256 | novel | 2,500 | 149.1132 | 154.9644 | 196.0181 | 210.7148 | 189.4916–228.4318 | 191.7859–197.7293 |
| warm_uncached_c2 / rrf60_256 | repeat_allowed | 2,500 | 170.7903 | 167.6395 | 198.4619 | 217.1003 | 194.9848–225.2318 | 196.2465–198.6050 |
| warm_uncached_c2 / rrf60_256 | novel | 2,500 | 150.2318 | 154.1189 | 195.3430 | 216.4154 | 191.3372–213.7039 | 193.7502–195.8795 |
| warm_uncached_c4 / minmax256 | repeat_allowed | 2,500 | 219.9170 | 215.5069 | 248.7490 | 274.6298 | 235.8570–270.1657 | 242.3788–252.7323 |
| warm_uncached_c4 / minmax256 | novel | 2,500 | 193.2089 | 193.4594 | 242.5027 | 264.4272 | 234.6385–259.3276 | 235.9303–247.6578 |
| warm_uncached_c4 / rrf60_256 | repeat_allowed | 2,500 | 215.6576 | 214.5901 | 240.6181 | 267.5104 | 237.9208–275.2637 | 238.8414–243.5196 |
| warm_uncached_c4 / rrf60_256 | novel | 2,500 | 189.3923 | 195.2296 | 240.5467 | 269.7067 | 235.3395–263.7647 | 236.9080–261.4521 |

Mean and percentile columns are medians of five restart estimates. Mean is the median of restart arithmetic means, and p50 is the median of restart p50s. The novel sequential RRF60 restart p95 reached 255.27 ms, while the slowest min-max restart was 154.84 ms. That spike is visible in the range and does not change the registered median-based gate. Dispersion columns show the min/max and inclusive quartiles of restart p95. Response time covers dispatch through serialized ranking. Verification is outside response time and inside workload throughput. The cache-hit values describe local, timer-scale work. The benchmark excludes network and UI transport. Per-protocol throughput contributions are at `results[scenario][arm][restart].latency[protocol].throughput_contribution_per_second` in the [aggregate JSON](hybrid_h03_serving_benchmark_results.json).

## Service and cache resources

| Workload / arm | Throughput req/s | Peak tree RSS KiB | Median steady RSS KiB | Median load ms | Hits / misses | Peak cache payload bytes | Errors / incomplete |
| --- | --- | --- | --- | --- | --- | --- | --- |
| warm_uncached_seq / minmax256 | 7.9047 | 775,260 | 750,884.0000 | 12,798.7940 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_seq / rrf60_256 | 8.0585 | 775,168 | 750,792.0000 | 12,420.0766 | 0 / 5,000 | 0 | 0 / 0 |
| warm_cache_hit_seq / minmax256 | 397,572.5809 | 775,028 | 750,776.0000 | 12,466.0349 | 5,000 / 0 | 2,816 | 0 / 0 |
| warm_cache_hit_seq / rrf60_256 | 358,834.8918 | 775,012 | 750,724.0000 | 12,377.3959 | 5,000 / 0 | 2,816 | 0 / 0 |
| cold_cache_hit_seq / minmax256 | 510,465.3044 | 774,960 | 749,704.0000 | 12,649.8949 | 5,000 / 0 | 176 | 0 / 0 |
| cold_cache_hit_seq / rrf60_256 | 335,199.7254 | 775,052 | 749,816.0000 | 13,051.0708 | 5,000 / 0 | 176 | 0 / 0 |
| warm_uncached_c2 / minmax256 | 11.6713 | 842,632 | 842,292.0000 | 12,719.1501 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_c2 / rrf60_256 | 11.5984 | 842,520 | 842,132.0000 | 12,356.0791 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_c4 / minmax256 | 17.5464 | 942,448 | 940,812.0000 | 12,930.6715 | 0 / 5,000 | 0 | 0 / 0 |
| warm_uncached_c4 / rrf60_256 | 17.9422 | 951,656 | 931,652.0000 | 12,419.3684 | 0 / 5,000 | 0 | 0 / 0 |

Throughput counts completed requests in the mixed-protocol measured window. Tree RSS includes the coordinator and service. Peak uses the larger of observed tree RSS and the conservative sum of service high-water and coordinator peak. The poll times out after 120 ms; events can wake it earlier, and scheduling can delay a sample. Cache-only windows that finish between polls use boundary RSS. Each restart retains RSS sample counts, method, steady mean and median, cache payload and shallow container bytes in JSON.

## Fresh-process observations

| Arm | Cold metric | Observations | Mean ms | p50 ms | Descriptive p95 ms |
| --- | --- | --- | --- | --- | --- |
| minmax256 | launch_to_ready_ms | 30 | 19,297.7102 | 19,390.6015 | 20,231.6763 |
| minmax256 | load_ms | 30 | 12,442.3808 | 12,495.2262 | 13,229.0304 |
| minmax256 | pooled_first_request_ms | 30 | 5.6287 | 5.4540 | 6.4226 |
| minmax256 | repeat_allowed | 15 | 5.6579 | 5.4403 | 6.6538 |
| minmax256 | novel | 15 | 5.5996 | 5.4923 | 6.1187 |
| rrf60_256 | launch_to_ready_ms | 30 | 19,322.3953 | 19,350.7948 | 20,668.5238 |
| rrf60_256 | load_ms | 30 | 12,459.9318 | 12,482.7869 | 13,291.7905 |
| rrf60_256 | pooled_first_request_ms | 30 | 5.8347 | 5.6141 | 6.8572 |
| rrf60_256 | repeat_allowed | 15 | 5.9515 | 5.7456 | 6.9748 |
| rrf60_256 | novel | 15 | 5.7180 | 5.5772 | 6.5181 |

Each arm has 30 first requests, 15 per protocol. The OS page cache remained in its normal state. Launch-to-ready includes interpreter startup, model loading and setup. Model-load time isolates service inputs and scorers. First requests began after readiness, with no warmup or response cache. Fresh-cold p95 is descriptive and p99 is unverified.

## Hard resources and disposition

Benchmark wall time was **4,993.499 s**. Private run scratch including its aggregate was 1,431,465 bytes, and pinned inference artifacts totaled 350,508,631 bytes. Effective memory limit was 2,147,483,648 bytes, with launch WSL MemAvailable of 7,285,583,872 bytes. Launch free space was 1,018,457,849,856 bytes in WSL and 29,127,675,904 bytes on the verified Windows VHD host. Swap-out increase was 0 pages. The JSON records WSL, CPU, affinity, dependency and one-thread pool evidence.

The pass supplies serving evidence for the registered in-process WSL fixture workload. Any deployment decision requires separate owner authorization.

[Verification and independent reviews](hybrid_h03_serving_benchmark_review.md)
