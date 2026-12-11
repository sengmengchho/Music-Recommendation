# P06.5 test results analysis

**Scope** — Reporting only from verified P06.4 aggregates. The deployment decision remains pending. [Execution record](phase06_test_execution.md)

## Main findings

- The frozen hybrid had the highest observed repeat-allowed NDCG@10 at **0.002147**, with a hit rate of **1.36%** among eligible queries. Novel NDCG@10 was **0.001580**, close to Item-KNN's **0.001566**. Statistical superiority is **NOT VERIFIED**. [Ranking evidence](phase06_test_evaluation.json)
- **28,268 of 28,444 test listeners were cold** (99.38%). All five models had identical cold-cohort NDCG at every K under both protocols. The personalized models used the frozen popularity fallback for empty histories. [Cohort evidence](phase06_test_evaluation.json)
- Content-based reached the widest catalog at K=20 under both protocols. Repeat-allowed catalog coverage was **0.227517%**. Every model recorded **0%** cold-listener long-tail exposure. [Coverage evidence](phase06_test_evaluation.json)
- Hybrid warm-query p95 was **278.79 ms** for both protocols together, versus **11.23 ms** for Item-KNN. The pooled p95 largely reflects reuse of one cold-start ranking. [Latency evidence](phase06_test_evaluation.json)

## Protocol and definitions

The locked catalog contains **1,369,130 training items**. Repeat-allowed can return training-history items. Novel discovery excludes the listener's training-history items from candidates and relevance. Ground truth is binary relevance on unique eligible held-out recording pairs. Ties use ascending catalog index and the frozen popularity order fills missing positions. [Approved lock](phase06_evaluation_lock.json)

| Metric | Calculation |
| --- | --- |
| Precision@K | Hits divided by K, averaged across eligible queries. |
| Recall@K | Hits divided by unique eligible recordings per query, then averaged. |
| NDCG@K | Binary discounted gain divided by ideal binary discounted gain at K, averaged across eligible queries. |
| MAP@K | Per-query sum of precision at hit positions divided by the smaller of K and eligible relevant recordings, then averaged. |
| Hit Rate@K | Queries with at least one hit divided by eligible queries. |
| User coverage | Queries with a nonempty list divided by all queries in scope. |
| Catalog coverage@K | Distinct recordings returned in the top K across queries in scope divided by training catalog size. |
| Long-tail share@K | Returned positions occupied by items in the lowest 80% of the training catalog by raw play count, with ties broken by ascending catalog index, divided by all returned positions. |

Eligible queries have at least one relevant item after catalog, history and date-slice filters. Unsupported queries remain in coverage and fallback counts. The five ranking metrics use only eligible queries.

## A. Ranking performance

| Model | Protocol | K | Precision | Recall | NDCG | MAP | Hit rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 5 | 0.001713 | 0.000394 | 0.001654 | 0.000791 | 0.007745 |
| Popularity | Repeat-allowed | 10 | 0.001335 | 0.000672 | 0.001478 | 0.000522 | 0.011271 |
| Popularity | Repeat-allowed | 20 | 0.000882 | 0.000895 | 0.001241 | 0.000348 | 0.014420 |
| Popularity | Novel-item discovery | 5 | 0.001690 | 0.000393 | 0.001625 | 0.000776 | 0.007629 |
| Popularity | Novel-item discovery | 10 | 0.001324 | 0.000671 | 0.001460 | 0.000515 | 0.011160 |
| Popularity | Novel-item discovery | 20 | 0.000873 | 0.000895 | 0.001227 | 0.000345 | 0.014187 |
| Content-based | Repeat-allowed | 5 | 0.002128 | 0.000499 | 0.002169 | 0.001168 | 0.008816 |
| Content-based | Repeat-allowed | 10 | 0.001795 | 0.000833 | 0.002018 | 0.000839 | 0.013160 |
| Content-based | Repeat-allowed | 20 | 0.001344 | 0.001104 | 0.001791 | 0.000639 | 0.016750 |
| Content-based | Novel-item discovery | 5 | 0.001765 | 0.000404 | 0.001707 | 0.000828 | 0.007818 |
| Content-based | Novel-item discovery | 10 | 0.001425 | 0.000695 | 0.001556 | 0.000570 | 0.011475 |
| Content-based | Novel-item discovery | 20 | 0.000968 | 0.000942 | 0.001325 | 0.000398 | 0.014691 |
| Item-KNN | Repeat-allowed | 5 | 0.001927 | 0.000468 | 0.001947 | 0.000984 | 0.008627 |
| Item-KNN | Repeat-allowed | 10 | 0.001662 | 0.000767 | 0.001845 | 0.000692 | 0.013412 |
| Item-KNN | Repeat-allowed | 20 | 0.001203 | 0.001027 | 0.001616 | 0.000495 | 0.017253 |
| Item-KNN | Novel-item discovery | 5 | 0.001753 | 0.000461 | 0.001745 | 0.000867 | 0.007945 |
| Item-KNN | Novel-item discovery | 10 | 0.001362 | 0.000748 | 0.001566 | 0.000593 | 0.011538 |
| Item-KNN | Novel-item discovery | 20 | 0.000895 | 0.000973 | 0.001322 | 0.000416 | 0.014691 |
| Implicit ALS | Repeat-allowed | 5 | 0.002028 | 0.000513 | 0.002009 | 0.001047 | 0.008501 |
| Implicit ALS | Repeat-allowed | 10 | 0.001713 | 0.000848 | 0.001887 | 0.000771 | 0.012594 |
| Implicit ALS | Repeat-allowed | 20 | 0.001266 | 0.001136 | 0.001667 | 0.000567 | 0.016183 |
| Implicit ALS | Novel-item discovery | 5 | 0.001702 | 0.000457 | 0.001689 | 0.000839 | 0.007692 |
| Implicit ALS | Novel-item discovery | 10 | 0.001337 | 0.000737 | 0.001527 | 0.000578 | 0.011286 |
| Implicit ALS | Novel-item discovery | 20 | 0.000873 | 0.000959 | 0.001289 | 0.000407 | 0.014313 |
| Frozen hybrid | Repeat-allowed | 5 | 0.002229 | 0.000596 | 0.002256 | 0.001222 | 0.008942 |
| Frozen hybrid | Repeat-allowed | 10 | 0.001939 | 0.000934 | 0.002147 | 0.000924 | 0.013601 |
| Frozen hybrid | Repeat-allowed | 20 | 0.001439 | 0.001232 | 0.001896 | 0.000686 | 0.017190 |
| Frozen hybrid | Novel-item discovery | 5 | 0.001765 | 0.000466 | 0.001743 | 0.000864 | 0.007945 |
| Frozen hybrid | Novel-item discovery | 10 | 0.001393 | 0.000750 | 0.001580 | 0.000605 | 0.011475 |
| Frozen hybrid | Novel-item discovery | 20 | 0.000946 | 0.000993 | 0.001357 | 0.000441 | 0.014691 |

The hybrid had the highest repeat-allowed precision, recall, NDCG and MAP at every K. Item-KNN had the highest repeat-allowed hit rate at K=20. In novel discovery, Item-KNN had the highest NDCG@5 and hit rate@10. Content-based had the highest precision at K=10 and K=20. The hybrid had the highest novel recall at each K. Absolute scores remain low. Hybrid repeat-allowed precision@10 was **0.1939%**. [Source metrics](phase06_test_evaluation.json) · [P06.4 cross-check](phase06_test_execution.md#evaluation-metrics)

## B. Warm and cold cohorts

A **warm listener** has a frozen training history. A **cold listener** has none, even if recordings they heard during test exist in the training catalog. A **warm item** has a training-catalog index. A **cold item** lacks one, even when a warm listener plays it. Cold items are outside the locked candidate catalog, so ranking accuracy on cold items is **NOT VERIFIED**. [Approved lock](phase06_evaluation_lock.json) · [Phase 03 item counts](phase03_validation.json)

| Scope | Warm recording keys | Cold recording keys | Cold item share |
| --- | --- | --- | --- |
| All test | 114,359 | 749,005 | 86.75% |
| November 29 UTC | 96,044 | 712,330 | 88.12% |
| Outside the burst | 29,574 | 46,270 | 61.01% |

Cold positives below count unique listener–item pairs. The preceding table counts distinct recordings. Listeners and pairs can overlap across the two date slices.

| Scope | Listener cohort | Queries | Repeat eligible / unsupported | Novel eligible / unsupported | Cold positive pairs | Repeat / novel eligible pairs |
| --- | --- | --- | --- | --- | --- | --- |
| All test | All | 28,444 | 15,881 / 12,563 | 15,860 / 12,584 | 857,145 | 219,902 / 201,454 |
| All test | Warm | 176 | 162 / 14 | 141 / 35 | 13,916 | 22,161 / 3,713 |
| All test | Cold | 28,268 | 15,719 / 12,549 | 15,719 / 12,549 | 843,229 | 197,741 / 197,741 |
| November 29 UTC | All | 27,900 | 15,406 / 12,494 | 15,379 / 12,521 | 814,187 | 189,494 / 187,658 |
| November 29 UTC | Warm | 155 | 118 / 37 | 91 / 64 | 3,528 | 2,487 / 651 |
| November 29 UTC | Cold | 27,745 | 15,288 / 12,457 | 15,288 / 12,457 | 810,659 | 187,007 / 187,007 |
| Outside the burst | All | 7,153 | 3,429 / 3,724 | 3,407 / 3,746 | 47,679 | 33,935 / 16,677 |
| Outside the burst | Warm | 152 | 145 / 7 | 123 / 29 | 10,562 | 20,379 / 3,121 |
| Outside the burst | Cold | 7,001 | 3,284 / 3,717 | 3,284 / 3,717 | 37,117 | 13,556 / 13,556 |

Triplets are ordered K=5 / 10 / 20. The warm and cold means use the corresponding eligible counts above.

| Model | Protocol | Warm NDCG | Cold NDCG | Warm hit rate | Cold hit rate |
| --- | --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 0.003897 / 0.002529 / 0.002533 | 0.001631 / 0.001467 / 0.001228 | 0.018519 / 0.018519 / 0.037037 | 0.007634 / 0.011197 / 0.014187 |
| Popularity | Novel-item discovery | 0.001036 / 0.000672 / 0.001208 | 0.001631 / 0.001467 / 0.001228 | 0.007092 / 0.007092 / 0.014184 | 0.007634 / 0.011197 / 0.014187 |
| Content-based | Repeat-allowed | 0.054396 / 0.055534 / 0.056463 | 0.001631 / 0.001467 / 0.001228 | 0.123457 / 0.203704 / 0.265432 | 0.007634 / 0.011197 / 0.014187 |
| Content-based | Novel-item discovery | 0.010219 / 0.011497 / 0.012229 | 0.001631 / 0.001467 / 0.001228 | 0.028369 / 0.042553 / 0.070922 | 0.007634 / 0.011197 / 0.014187 |
| Item-KNN | Repeat-allowed | 0.032646 / 0.038563 / 0.039310 | 0.001631 / 0.001467 / 0.001228 | 0.104938 / 0.228395 / 0.314815 | 0.007634 / 0.011197 / 0.014187 |
| Item-KNN | Novel-item discovery | 0.014499 / 0.012593 / 0.011882 | 0.001631 / 0.001467 / 0.001228 | 0.042553 / 0.049645 / 0.070922 | 0.007634 / 0.011197 / 0.014187 |
| Implicit ALS | Repeat-allowed | 0.038720 / 0.042703 / 0.044346 | 0.001631 / 0.001467 / 0.001228 | 0.092593 / 0.148148 / 0.209877 | 0.007634 / 0.011197 / 0.014187 |
| Implicit ALS | Novel-item discovery | 0.008128 / 0.008285 / 0.008095 | 0.001631 / 0.001467 / 0.001228 | 0.014184 / 0.021277 / 0.028369 | 0.007634 / 0.011197 / 0.014187 |
| Frozen hybrid | Repeat-allowed | 0.062934 / 0.068144 / 0.066791 | 0.001631 / 0.001467 / 0.001228 | 0.135802 / 0.246914 / 0.308642 | 0.007634 / 0.011197 / 0.014187 |
| Frozen hybrid | Novel-item discovery | 0.014227 / 0.014212 / 0.015832 | 0.001631 / 0.001467 / 0.001228 | 0.042553 / 0.042553 / 0.070922 | 0.007634 / 0.011197 / 0.014187 |

The full test has **162** eligible warm queries for repeat-allowed and **141** for novel discovery. Pooled means are dominated by the much larger cold cohort. [Cohort evidence](phase06_test_evaluation.json)

## C. Coverage and diversity

All models returned nonempty lists for **100%** of queries, including both date slices and both listener cohorts. The locked tail comprises **1,095,304 of 1,369,130** training items. Tail share counts recommendation positions, so showing the same item to many users can contribute many positions. Catalog coverage counts that item once.

| Model | Protocol | K | Catalog coverage | All long-tail share | Warm long-tail share | Cold long-tail share |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 5 | 0.000365% | 0.000000% | 0.000000% | 0.000000% |
| Popularity | Repeat-allowed | 10 | 0.000730% | 0.000000% | 0.000000% | 0.000000% |
| Popularity | Repeat-allowed | 20 | 0.001461% | 0.000000% | 0.000000% | 0.000000% |
| Popularity | Novel-item discovery | 5 | 0.001607% | 0.000000% | 0.000000% | 0.000000% |
| Popularity | Novel-item discovery | 10 | 0.002849% | 0.000000% | 0.000000% | 0.000000% |
| Popularity | Novel-item discovery | 20 | 0.005040% | 0.000000% | 0.000000% | 0.000000% |
| Content-based | Repeat-allowed | 5 | 0.057701% | 0.405709% | 65.568182% | 0.000000% |
| Content-based | Repeat-allowed | 10 | 0.114306% | 0.392701% | 63.465909% | 0.000000% |
| Content-based | Repeat-allowed | 20 | 0.227517% | 0.382330% | 61.789773% | 0.000000% |
| Content-based | Novel-item discovery | 5 | 0.056094% | 0.479539% | 77.500000% | 0.000000% |
| Content-based | Novel-item discovery | 10 | 0.111458% | 0.462312% | 74.715909% | 0.000000% |
| Content-based | Novel-item discovery | 20 | 0.219702% | 0.455632% | 73.636364% | 0.000000% |
| Item-KNN | Repeat-allowed | 5 | 0.046015% | 0.064689% | 10.454545% | 0.000000% |
| Item-KNN | Repeat-allowed | 10 | 0.089911% | 0.056251% | 9.090909% | 0.000000% |
| Item-KNN | Repeat-allowed | 20 | 0.171788% | 0.059591% | 9.630682% | 0.000000% |
| Item-KNN | Novel-item discovery | 5 | 0.051858% | 0.050626% | 8.181818% | 0.000000% |
| Item-KNN | Novel-item discovery | 10 | 0.099479% | 0.055196% | 8.920455% | 0.000000% |
| Item-KNN | Novel-item discovery | 20 | 0.186104% | 0.053087% | 8.579545% | 0.000000% |
| Implicit ALS | Repeat-allowed | 5 | 0.049301% | 0.007734% | 1.250000% | 0.000000% |
| Implicit ALS | Repeat-allowed | 10 | 0.091372% | 0.010195% | 1.647727% | 0.000000% |
| Implicit ALS | Repeat-allowed | 20 | 0.170473% | 0.016524% | 2.670455% | 0.000000% |
| Implicit ALS | Novel-item discovery | 5 | 0.046964% | 0.000703% | 0.113636% | 0.000000% |
| Implicit ALS | Novel-item discovery | 10 | 0.085894% | 0.002109% | 0.340909% | 0.000000% |
| Implicit ALS | Novel-item discovery | 20 | 0.152652% | 0.004043% | 0.653409% | 0.000000% |
| Frozen hybrid | Repeat-allowed | 5 | 0.055291% | 0.166643% | 26.931818% | 0.000000% |
| Frozen hybrid | Repeat-allowed | 10 | 0.108682% | 0.174729% | 28.238636% | 0.000000% |
| Frozen hybrid | Repeat-allowed | 20 | 0.213274% | 0.192132% | 31.051136% | 0.000000% |
| Frozen hybrid | Novel-item discovery | 5 | 0.057044% | 0.184222% | 29.772727% | 0.000000% |
| Frozen hybrid | Novel-item discovery | 10 | 0.110070% | 0.193011% | 31.193182% | 0.000000% |
| Frozen hybrid | Novel-item discovery | 20 | 0.212179% | 0.200921% | 32.471591% | 0.000000% |

At K=20, content-based placed **61.79%** of repeat-allowed warm positions and **73.64%** of novel warm positions in the tail. Its pooled shares were below 0.5% in both protocols because cold recommendations had zero tail positions. Artist-level diversity and item-level fairness are **NOT VERIFIED**. [Coverage and exposure evidence](phase06_test_evaluation.json)

## D. Fallback and unsupported queries

Triplets are K=5 / 10 / 20 and include every query. Popularity is the native baseline and records zero fallback positions. Other models count positions assigned by the shared popularity fill.

| Model | Protocol | Queries with any fallback | Entirely fallback queries | Fallback positions |
| --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Popularity | Novel-item discovery | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Content-based | Repeat-allowed | 28,268 / 28,268 / 28,268 | 28,268 / 28,268 / 28,268 | 141,340 / 282,680 / 565,360 |
| Content-based | Novel-item discovery | 28,268 / 28,268 / 28,268 | 28,268 / 28,268 / 28,268 | 141,340 / 282,680 / 565,360 |
| Item-KNN | Repeat-allowed | 28,287 / 28,287 / 28,287 | 28,287 / 28,287 / 28,287 | 141,435 / 282,870 / 565,740 |
| Item-KNN | Novel-item discovery | 28,287 / 28,287 / 28,287 | 28,287 / 28,287 / 28,287 | 141,435 / 282,870 / 565,740 |
| Implicit ALS | Repeat-allowed | 28,268 / 28,268 / 28,268 | 28,268 / 28,268 / 28,268 | 141,340 / 282,680 / 565,360 |
| Implicit ALS | Novel-item discovery | 28,268 / 28,268 / 28,268 | 28,268 / 28,268 / 28,268 | 141,340 / 282,680 / 565,360 |
| Frozen hybrid | Repeat-allowed | 28,268 / 28,268 / 28,268 | 28,268 / 28,268 / 28,268 | 141,340 / 282,680 / 565,360 |
| Frozen hybrid | Novel-item discovery | 28,268 / 28,268 / 28,268 | 28,268 / 28,268 / 28,268 | 141,340 / 282,680 / 565,360 |

The hybrid's cold cohort contributed **565,360** fully fallback positions at repeat-allowed K=20. Item-KNN also had 19 fully fallback warm queries in both protocols. In total, **12,563** repeat-allowed queries (44.17%) and **12,584** novel queries (44.24%) lacked eligible positives. There were **857,145** cold listener–item positive pairs outside the catalog. A list can earn zero hits and still count toward user coverage, even for a query with no eligible positive. [Fallback and eligibility evidence](phase06_test_evaluation.json)

## E. Latency and computational performance

The WSL Ubuntu benchmark used CPython 3.12.9 and one BLAS thread. Per-query timings include both protocols and source retrieval when computed. The first cold request computes the ranking. Later cold requests reuse it. The cached-only mean subtracts the first request's time from the cold timing sum before division by the cached count. Exact cached-only p50 and p95 are **NOT VERIFIED** because the aggregate contains pooled cold quantiles.

| Model | Pooled mean / p50 / p95 (ms) | Warm mean / p50 / p95 (ms) | Cold pooled mean / p50 / p95 (ms) | First cold (ms) | Cached-only mean (ms) | Model run (s) |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.816664 / 0.000310 / 0.000581 | 130.940634 / 129.207022 / 181.492204 | 0.006497 / 0.000310 / 0.000561 | 173.635 | 0.000354 | 35.58 |
| Content-based | 0.312864 / 0.000291 / 0.000541 | 50.408480 / 49.951815 / 59.082078 | 0.000963 / 0.000291 / 0.000531 | 18.391 | 0.000312 | 33.51 |
| Item-KNN | 0.026957 / 0.000241 / 0.000491 | 4.236157 / 3.235989 / 11.228900 | 0.000750 / 0.000241 / 0.000481 | 13.422 | 0.000275 | 14.01 |
| Implicit ALS | 0.185397 / 0.000271 / 0.000521 | 29.851862 / 29.302007 / 34.070049 | 0.000690 / 0.000270 / 0.000511 | 10.929 | 0.000303 | 18.74 |
| Frozen hybrid | 1.344585 / 0.000290 / 0.000591 | 217.170815 / 215.160639 / 278.786940 | 0.000825 / 0.000290 / 0.000571 | 12.211 | 0.000393 | 56.24 |

The full run took **165.55s** and peaked at **1091.71 MiB** RSS. Hybrid warm p95 was **24.8×** Item-KNN's. Pooled latency is dominated by cached cold requests. Concurrent serving throughput and cache misses in deployment are **NOT VERIFIED**. [Execution environment](phase06_test_execution.md#fallback-and-latency) · [Timing evidence](phase06_test_evaluation.json)

## F. November 29 UTC and outside the burst

The burst contains **1,377,522 of 1,485,080** test events (92.76%). Rankings stay fixed and relevance is slice-specific. Triplets show pooled NDCG at K=5 / 10 / 20.

| Model | Protocol | Burst NDCG | Outside-burst NDCG | Outside minus burst NDCG@10 |
| --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 0.001550 / 0.001403 / 0.001178 | 0.001176 / 0.001169 / 0.001165 | -0.000233 |
| Popularity | Novel-item discovery | 0.001531 / 0.001391 / 0.001169 | 0.001141 / 0.001149 / 0.001143 | -0.000242 |
| Content-based | Repeat-allowed | 0.001584 / 0.001519 / 0.001313 | 0.003418 / 0.003248 / 0.003257 | +0.001729 |
| Content-based | Novel-item discovery | 0.001559 / 0.001448 / 0.001229 | 0.001443 / 0.001547 / 0.001590 | +0.000099 |
| Item-KNN | Repeat-allowed | 0.001626 / 0.001500 / 0.001295 | 0.002243 / 0.002521 / 0.002492 | +0.001021 |
| Item-KNN | Novel-item discovery | 0.001605 / 0.001463 / 0.001244 | 0.001366 / 0.001324 / 0.001278 | -0.000139 |
| Implicit ALS | Repeat-allowed | 0.001766 / 0.001639 / 0.001421 | 0.002457 / 0.002660 / 0.002757 | +0.001021 |
| Implicit ALS | Novel-item discovery | 0.001587 / 0.001450 / 0.001230 | 0.001184 / 0.001199 / 0.001162 | -0.000251 |
| Frozen hybrid | Repeat-allowed | 0.001743 / 0.001595 / 0.001413 | 0.003397 / 0.003706 / 0.003574 | +0.002111 |
| Frozen hybrid | Novel-item discovery | 0.001598 / 0.001472 / 0.001279 | 0.001407 / 0.001427 / 0.001464 | -0.000045 |

At K=10, pooled repeat-allowed NDCG rose outside the burst for all four personalized models and fell for popularity. The hybrid rose from **0.001595** to **0.003706**. Only content-based improved outside the burst on novel NDCG@10. For repeat-allowed, the warm eligible count rose from **118** to **145** while the cold eligible count fell from **15,288** to **3,284**. Changing cohort mix and slice-specific relevance affect these comparisons. A causal burst effect is **NOT VERIFIED**. [Temporal evidence](phase06_test_evaluation.json)

![Burst and outside-burst NDCG at 10 and warm and cold long-tail share at 20](figures/phase06_test_comparison.png)

## G. Strengths and limitations

| Model | Strength observed in this test | Limitation |
| --- | --- | --- |
| Popularity | Provides a common ranking for listeners with no training history. | Very low catalog coverage and zero tail exposure. |
| Content-based | Widest catalog coverage at K=20 and highest warm tail exposure. | Low novel hit rates and cold results identical to the popularity baseline. |
| Item-KNN | Lowest warm p95 and highest repeat-allowed hit rate at K=20. | Extra warm fallbacks and limited catalog reach. |
| Implicit ALS | Warm repeat-allowed NDCG exceeds the popularity baseline. | Low warm novel NDCG and little tail exposure. |
| Frozen hybrid | Highest observed repeat-allowed NDCG across K. | Highest warm p95, low absolute hit rates, and unchanged cold-start accuracy. |

The 176 warm listeners, low catalog coverage, unsupported queries and zero tail positions for cold listeners limit generalization. Significance and confidence intervals for model differences are **NOT VERIFIED**. Provenance, consent and redistribution constraints remain open. [Risk register](../Tracking.md#7-blockers-risks-and-decisions)

## Verification and evidence

- The checker validated **1,620 ranking and coverage metric values** across five models, two protocols, three scopes, three listener cohorts and three cutoffs. It compared all 30 original execution rows and checked metric denominators, pooled cohort calculations and fallback positions.
- `scripts/report_phase06_test.py` renders this report and the figure from pinned aggregates. Its `--check` mode verifies both artifacts without writing files. The P06.4 test scores and lock are preserved.
- [Aggregate JSON](phase06_test_evaluation.json) and the [evaluation notebook](../notebooks/09_model_evaluation.ipynb) retain the full multi-K metrics for every cohort and slice. The report and figure use aggregate evidence only.
