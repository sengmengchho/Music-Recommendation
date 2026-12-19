# P06A4-H02 candidate head expansion

**Decision** — The 512-head candidate passed the preliminary validation quality gate. The 256-head Frozen Hybrid reference reproduced its archived ordered ranking and native/fill digest and full protocol aggregates before any 512-head fusion. Per-source 256 heads matched each 512 prefix independently. Both arms used the same validation listeners, recording universe, masks, positives, weights, score sources, tie order and fallback. See the [registry](hybrid_h02_experiment_registry.md) and [aggregate results](hybrid_h02_results.json).

## Paired quality and support

| Warm NDCG@10 | 256 | 512 | Δ | 95% paired CI | One-sided 95% lower | NI margin | NI pass |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed | 0.060422 | 0.065792 | 0.005370 | [0.001054, 0.010448] | 0.001661 | 0.002000 | Yes |
| Novel | 0.001791 | 0.002428 | 0.000637 | [0.000000, 0.001911] | 0.000000 | 0.000090 | Yes |

The primary effect was +0.005370 (+8.89% relative). The [registered rule](hybrid_h02_experiment_registry.md#contrast-and-decision-rule) requires “at least 5% relative and 0.0005 absolute primary gain, a positive paired lower bound, and Holm-adjusted p at most 0.05.” The 0.003021 minimum gain applies to the point estimate. The separate two-sided 95% lower bound was positive at 0.001054. It remains below 0.003021, so the evidence does not establish that the underlying gain is at least the minimum. The primary one-sided paired permutation p was 0.008440 from 100,000 sign flips with add-one correction, seed 42. Provisional Holm p was 0.025320 across the prescribed three-hypothesis family, with placeholder raw p=1 for unexecuted H03 and H04. These placeholders are not observed p-values.

Intervals are listener-paired stratified percentile bootstrap intervals from 10,000 draws, seed 42, with short and long history bands fixed. Non-inferiority passes when the one-sided 95% lower bound is at least the **negative** allowed margin, calculated as min(5% of the warm reference, 0.002 repeat or 0.001 novel). This gives 0.002000 repeat and 0.000090 novel. The novel bootstrap lower quantiles are actually zero, without clipping. The fraction of zero draws was not retained. Novel is a secondary and non-inferiority endpoint, so no novel superiority p-value is reported. H01 and H02 used the same validation partition. These results serve development only, and no independent holdout was scored.

| Protocol / cohort | Eligible listeners / positives | 256 NDCG@10 | 512 NDCG@10 | Newly recovered pairs | 256 / 512 union recall |
| --- | --- | --- | --- | --- | --- |
| Repeat-allowed / all | 148 / 24,872 | 0.054706 | 0.059568 | 1,969 | 20.67% / 30.86% |
| Repeat-allowed / warm | 134 / 24,595 | 0.060422 | 0.065792 | 1,969 | 22.83% / 34.08% |
| Repeat-allowed / cold | 14 / 277 | 0.000000 | 0.000000 | 0 | 0.00% / 0.00% |
| Repeat-allowed / short | 84 / 8,774 | 0.084648 | 0.091793 | 1,228 | 31.99% / 46.39% |
| Repeat-allowed / long | 50 / 15,821 | 0.019721 | 0.022109 | 741 | 7.45% / 13.40% |
| Novel / all | 123 / 3,838 | 0.001587 | 0.002151 | 106 | 6.40% / 9.04% |
| Novel / warm | 109 / 3,561 | 0.001791 | 0.002428 | 106 | 7.22% / 10.20% |
| Novel / cold | 14 / 277 | 0.000000 | 0.000000 | 0 | 0.00% / 0.00% |
| Novel / short | 63 / 1,333 | 0.001747 | 0.002849 | 58 | 9.76% / 13.68% |
| Novel / long | 46 / 2,228 | 0.001851 | 0.001851 | 48 | 3.74% / 5.44% |

Cold and individual history-band results remain descriptive under the registered support rules. Validation does not support claims about previously unknown recordings outside the frozen catalog. UTC-day block sensitivity is unverified for the frozen aggregate relevance representation. See the [accepted protocol](evaluation_plan.md).

## Warm candidate retrieval

| Protocol / head | Raw union positives | Mean union recall | Positive fusion positives | Mean positive-fusion recall | Oracle HR@10 | Oracle Recall@10 |
| --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed / 256 | 3,327 | 22.83% | 3,308 | 22.64% | 85.82% | 11.44% |
| Repeat-allowed / 512 | 5,296 | 34.08% | 5,277 | 34.03% | 91.04% | 15.76% |
| Novel / 256 | 165 | 7.22% | 163 | 7.21% | 45.87% | 7.13% |
| Novel / 512 | 271 | 10.20% | 268 | 10.19% | 54.13% | 9.80% |

| Protocol | Newly recovered pairs | Listeners gaining a pair | Actual positive pairs at 512 | Fixed-anchor positive pairs |
| --- | --- | --- | --- | --- |
| Repeat-allowed | 1,969 | 112 | 5,277 | 3,308 |
| Novel | 106 | 33 | 268 | 163 |

Union recall and oracle metrics are per-eligible-listener means. Newly recovered pairs are unique within listener and protocol. Oracle Hit Rate is whether the union contains any positive. Oracle Recall@K is the maximum recall when ordering union positives first. Positive-fusion reach includes only strictly positive fused scores. The fixed-anchor column uses the frozen 256-head min and max to score expanded positions descriptively; it produces no ranking, statistical trial or deployment candidate. Positive reach was unchanged under the fixed 256 anchor, while recomputing min-max at 512 admitted additional positively scored relevant pairs. Oracle metrics at all three cutoffs and excluded cold positives are in the JSON.

## Warm ranked metrics

All five ranked metrics are means over eligible listeners. At fixed K, average Precision@K also equals total hits divided by K times the eligible listener count. Recall, NDCG and MAP use each listener’s eligible relevance before averaging.

| Protocol / head | K | Precision | Recall | NDCG | MAP | Hit Rate | Native hits | Fill hits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed / 256 | 5 | 0.056716 | 0.005070 | 0.056482 | 0.043458 | 0.134328 | 38 | 0 |
| Repeat-allowed / 256 | 10 | 0.061194 | 0.008879 | 0.060422 | 0.039239 | 0.223881 | 82 | 0 |
| Repeat-allowed / 256 | 20 | 0.056716 | 0.014545 | 0.058841 | 0.032007 | 0.298507 | 152 | 0 |
| Repeat-allowed / 512 | 5 | 0.064179 | 0.004911 | 0.060747 | 0.045498 | 0.156716 | 43 | 0 |
| Repeat-allowed / 512 | 10 | 0.068657 | 0.009525 | 0.065792 | 0.042829 | 0.238806 | 92 | 0 |
| Repeat-allowed / 512 | 20 | 0.063433 | 0.015372 | 0.064418 | 0.037521 | 0.298507 | 170 | 0 |
| Novel / 256 | 5 | 0.003670 | 0.000942 | 0.002759 | 0.000979 | 0.018349 | 2 | 0 |
| Novel / 256 | 10 | 0.001835 | 0.000942 | 0.001791 | 0.000489 | 0.018349 | 2 | 0 |
| Novel / 256 | 20 | 0.003211 | 0.002438 | 0.002945 | 0.000470 | 0.055046 | 7 | 0 |
| Novel / 512 | 5 | 0.003670 | 0.000942 | 0.002759 | 0.000979 | 0.018349 | 2 | 0 |
| Novel / 512 | 10 | 0.002752 | 0.001177 | 0.002428 | 0.000604 | 0.027523 | 3 | 0 |
| Novel / 512 | 20 | 0.003211 | 0.002438 | 0.003017 | 0.000497 | 0.055046 | 7 | 0 |

## Warm coverage and diversity

| Protocol / head | K | User coverage | Catalog coverage | Long-tail share | Mean distinct artist credits | Known-credit share | Same-credit pair share |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed / 256 | 5 | 100.00% | 0.04% | 26.23% | 3.166667 | 100.00% | 34.64% |
| Repeat-allowed / 256 | 10 | 100.00% | 0.09% | 27.90% | 5.304348 | 100.00% | 35.68% |
| Repeat-allowed / 256 | 20 | 100.00% | 0.17% | 30.83% | 9.260870 | 100.00% | 34.18% |
| Repeat-allowed / 512 | 5 | 100.00% | 0.04% | 23.04% | 3.086957 | 100.00% | 37.25% |
| Repeat-allowed / 512 | 10 | 100.00% | 0.09% | 25.07% | 5.123188 | 100.00% | 37.95% |
| Repeat-allowed / 512 | 20 | 100.00% | 0.17% | 28.88% | 8.920290 | 100.00% | 35.89% |
| Novel / 256 | 5 | 100.00% | 0.05% | 29.28% | 3.702899 | 100.00% | 21.38% |
| Novel / 256 | 10 | 100.00% | 0.09% | 30.43% | 6.297101 | 100.00% | 24.52% |
| Novel / 256 | 20 | 100.00% | 0.17% | 31.34% | 11.275362 | 100.00% | 24.48% |
| Novel / 512 | 5 | 100.00% | 0.05% | 28.84% | 3.681159 | 100.00% | 22.03% |
| Novel / 512 | 10 | 100.00% | 0.09% | 29.35% | 6.311594 | 100.00% | 24.19% |
| Novel / 512 | 20 | 100.00% | 0.17% | 30.72% | 11.050725 | 100.00% | 25.31% |

Coverage uses all queries issued to the cohort and the union of protocol-eligible items. The JSON also reports Phase 06-compatible full-catalog coverage, all/cold/history strata, unsupported queries, fallback counts, and known artist pair support. Long-tail exposure uses the lowest 80% of raw training play counts with index tie-breaking. The artist measure uses whole normalized training display credits. Distinct credits and same-credit pairs are a proxy for artist diversity because verified primary-artist identities are unavailable here.

The gains were uneven. Warm repeat Recall@5 slipped from 0.005070 to 0.004911, and repeat Hit Rate@20 held at 0.298507. At K=10, repeat long-tail exposure fell from 27.90% to 25.07% and mean distinct credits fell from 5.30 to 5.12. Novel long-tail exposure fell from 30.43% to 29.35%. Repeat same-credit pair share rose from 34.64% to 37.25% at K=5 and from 35.68% to 37.95% at K=10. Novel warm metrics at K=5 were unchanged, native hits at 10 rose from two to three, and NDCG@20 rose from 0.002945 to 0.003017. Its paired interval includes zero, so report non-inferiority as passed and treat the apparent gain as secondary. Neither head size produced a cold fallback hit in either protocol through K=20. The cold cohorts remain below the inference floor. Catalog coverage values are rounded in the tables. Use the full-precision JSON to compare small changes.

## Resource and scope

Instrumented validation comparison ran for **72.820 s**, peaked at **731,524 KiB RSS**, and recorded **0** new swap-out pages. It retained 6,562,872 bytes of numeric head arrays at cache peak and wrote a single 79,099-byte owner-only aggregate. Shared cached heads and batch timing do not establish uncached p95, steady-state memory, concurrency, or serving resource guardrails. No other policy and no production workload ran. [Verification and review](hybrid_h02_review.md)
