# P06.4 locked test execution record

**Status** — P06.4 completed under the separately authorized lock. P06.5–P06.7 await owner authorization.

The owner approved the [evaluation lock](phase06_evaluation_lock.json) with SHA-256 `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472`. The runner verified that exact digest, reproduced the locked protocol and verified the input hashes before parsing test records.

| Input | Actual SHA-256 | Verification |
| --- | --- | --- |
| test_queries.parquet | `7b1ec4689d1fb65438c744d163c8c7f97c131baf2d3888a1cec738ec49ef2708` | Exact match to lock |
| test_relevance.parquet | `2b063c3001beff0b04dd464bb40302a04e36833bf9d5bd3a56262f68a05709b7` | Exact match to lock |

Command ran under WSL Ubuntu with CPython **3.12.9** and one BLAS thread.

```bash
.venv/bin/python -B scripts/evaluate_models.py --approved-lock-sha256 f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472
```

The evaluation exited 0 in **165.55s** with **1091.71 MiB** peak RSS. Six targeted tests passed in **8.65s**. The aggregate notebook executed successfully in **9.04 seconds** with no saved outputs. There were no execution failures or protocol deviations. The frozen configurations, rules and denominators were preserved. Test results were recorded as evidence for the authorized run and were not used for selection or tuning.

## Evaluation metrics

| Model | Protocol | K | Precision | Recall | NDCG | MAP | Hit rate | Catalog coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 5 | 0.001713 | 0.000394 | 0.001654 | 0.000791 | 0.007745 | 0.000365% |
| Popularity | Repeat-allowed | 10 | 0.001335 | 0.000672 | 0.001478 | 0.000522 | 0.011271 | 0.000730% |
| Popularity | Repeat-allowed | 20 | 0.000882 | 0.000895 | 0.001241 | 0.000348 | 0.014420 | 0.001461% |
| Popularity | Novel | 5 | 0.001690 | 0.000393 | 0.001625 | 0.000776 | 0.007629 | 0.001607% |
| Popularity | Novel | 10 | 0.001324 | 0.000671 | 0.001460 | 0.000515 | 0.011160 | 0.002849% |
| Popularity | Novel | 20 | 0.000873 | 0.000895 | 0.001227 | 0.000345 | 0.014187 | 0.005040% |
| Content-based | Repeat-allowed | 5 | 0.002128 | 0.000499 | 0.002169 | 0.001168 | 0.008816 | 0.057701% |
| Content-based | Repeat-allowed | 10 | 0.001795 | 0.000833 | 0.002018 | 0.000839 | 0.013160 | 0.114306% |
| Content-based | Repeat-allowed | 20 | 0.001344 | 0.001104 | 0.001791 | 0.000639 | 0.016750 | 0.227517% |
| Content-based | Novel | 5 | 0.001765 | 0.000404 | 0.001707 | 0.000828 | 0.007818 | 0.056094% |
| Content-based | Novel | 10 | 0.001425 | 0.000695 | 0.001556 | 0.000570 | 0.011475 | 0.111458% |
| Content-based | Novel | 20 | 0.000968 | 0.000942 | 0.001325 | 0.000398 | 0.014691 | 0.219702% |
| Item-KNN | Repeat-allowed | 5 | 0.001927 | 0.000468 | 0.001947 | 0.000984 | 0.008627 | 0.046015% |
| Item-KNN | Repeat-allowed | 10 | 0.001662 | 0.000767 | 0.001845 | 0.000692 | 0.013412 | 0.089911% |
| Item-KNN | Repeat-allowed | 20 | 0.001203 | 0.001027 | 0.001616 | 0.000495 | 0.017253 | 0.171788% |
| Item-KNN | Novel | 5 | 0.001753 | 0.000461 | 0.001745 | 0.000867 | 0.007945 | 0.051858% |
| Item-KNN | Novel | 10 | 0.001362 | 0.000748 | 0.001566 | 0.000593 | 0.011538 | 0.099479% |
| Item-KNN | Novel | 20 | 0.000895 | 0.000973 | 0.001322 | 0.000416 | 0.014691 | 0.186104% |
| Implicit ALS | Repeat-allowed | 5 | 0.002028 | 0.000513 | 0.002009 | 0.001047 | 0.008501 | 0.049301% |
| Implicit ALS | Repeat-allowed | 10 | 0.001713 | 0.000848 | 0.001887 | 0.000771 | 0.012594 | 0.091372% |
| Implicit ALS | Repeat-allowed | 20 | 0.001266 | 0.001136 | 0.001667 | 0.000567 | 0.016183 | 0.170473% |
| Implicit ALS | Novel | 5 | 0.001702 | 0.000457 | 0.001689 | 0.000839 | 0.007692 | 0.046964% |
| Implicit ALS | Novel | 10 | 0.001337 | 0.000737 | 0.001527 | 0.000578 | 0.011286 | 0.085894% |
| Implicit ALS | Novel | 20 | 0.000873 | 0.000959 | 0.001289 | 0.000407 | 0.014313 | 0.152652% |
| Frozen hybrid | Repeat-allowed | 5 | 0.002229 | 0.000596 | 0.002256 | 0.001222 | 0.008942 | 0.055291% |
| Frozen hybrid | Repeat-allowed | 10 | 0.001939 | 0.000934 | 0.002147 | 0.000924 | 0.013601 | 0.108682% |
| Frozen hybrid | Repeat-allowed | 20 | 0.001439 | 0.001232 | 0.001896 | 0.000686 | 0.017190 | 0.213274% |
| Frozen hybrid | Novel | 5 | 0.001765 | 0.000466 | 0.001743 | 0.000864 | 0.007945 | 0.057044% |
| Frozen hybrid | Novel | 10 | 0.001393 | 0.000750 | 0.001580 | 0.000605 | 0.011475 | 0.110070% |
| Frozen hybrid | Novel | 20 | 0.000946 | 0.000993 | 0.001357 | 0.000441 | 0.014691 | 0.212179% |

The [aggregate evaluation JSON](phase06_test_evaluation.json) and [notebook](../notebooks/09_model_evaluation.ipynb) carry all K values, both protocols, all listener cohorts and both date slices. Metric means use eligible queries. Unsupported queries and cold-item positives remain in reporting. The ranking is computed once per protocol and evaluated against slice-specific relevance.

## Cohorts and November 29

| Scope | Listeners | Warm / cold items | Repeat eligible / unsupported | Novel eligible / unsupported |
| --- | --- | --- | --- | --- |
| All test | 28,444 | 114,359 / 749,005 | 15,881 / 12,563 | 15,860 / 12,584 |
| November 29 UTC | 27,900 | 96,044 / 712,330 | 15,406 / 12,494 | 15,379 / 12,521 |
| Outside November 29 | 7,153 | 29,574 / 46,270 | 3,429 / 3,724 | 3,407 / 3,746 |

| Model | Protocol | Warm NDCG@10 | Cold NDCG@10 | Nov 29 NDCG@10 | Outside Nov 29 NDCG@10 |
| --- | --- | --- | --- | --- | --- |
| Popularity | Repeat-allowed | 0.002529 | 0.001467 | 0.001403 | 0.001169 |
| Popularity | Novel | 0.000672 | 0.001467 | 0.001391 | 0.001149 |
| Content-based | Repeat-allowed | 0.055534 | 0.001467 | 0.001519 | 0.003248 |
| Content-based | Novel | 0.011497 | 0.001467 | 0.001448 | 0.001547 |
| Item-KNN | Repeat-allowed | 0.038563 | 0.001467 | 0.001500 | 0.002521 |
| Item-KNN | Novel | 0.012593 | 0.001467 | 0.001463 | 0.001324 |
| Implicit ALS | Repeat-allowed | 0.042703 | 0.001467 | 0.001639 | 0.002660 |
| Implicit ALS | Novel | 0.008285 | 0.001467 | 0.001450 | 0.001199 |
| Frozen hybrid | Repeat-allowed | 0.068144 | 0.001467 | 0.001595 | 0.003706 |
| Frozen hybrid | Novel | 0.014212 | 0.001467 | 0.001472 | 0.001427 |

Warm/cold item counts are the distinct held-out keys already verified in Phase 03. A cold item lacks a training-catalog index. Listener counts from November 29 and its complement can overlap. The JSON also records user coverage, long-tail positions, unsupported warm and cold queries, and cold-item positives for each scope.

## Fallback and latency

| Model | Repeat queries with fill @20 | Novel queries with fill @20 | Warm p95, both protocols (ms) | Cold initial ranking (ms) | Cold cached p95 (ms) |
| --- | --- | --- | --- | --- | --- |
| Popularity | 0 | 0 | 181.49 | 173.64 | 0.0006 |
| Content-based | 28,268 | 28,268 | 59.08 | 18.39 | 0.0005 |
| Item-KNN | 28,287 | 28,287 | 11.23 | 13.42 | 0.0005 |
| Implicit ALS | 28,268 | 28,268 | 34.07 | 10.93 | 0.0005 |
| Frozen hybrid | 28,268 | 28,268 | 278.79 | 12.21 | 0.0006 |

First cold query computes the shared cold rankings. Later cold queries reuse identical results. Timings include source scoring and retrieval when a ranking is computed. The aggregate JSON preserves entirely fallback queries, fallback positions at every K and cold, warm and pooled latency. All reports contain aggregates. Row-level test relevance, models and source artifacts remain in private WSL storage.
