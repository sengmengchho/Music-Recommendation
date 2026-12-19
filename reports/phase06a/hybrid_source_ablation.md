# P06A4-H01 Descriptive source ablation

Each arm removes one precomputed native head from the frozen size-256 union. The same evaluation masks, source weights, available-head renormalization, min-max transform, protocol relevance and independent popularity fill remain in place. Dropping the Popularity native head leaves its fill policy in place. The original head of every other source is reused without re-scoring. Baseline parity and paired warm support were checked before any ablation ran.

| Protocol / native head removed | Warm eligible listeners / positives | Warm union recall | Δ union positive pairs | Warm NDCG@5 | Warm NDCG@10 | Warm NDCG@20 | Warm fill positions at 20 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat / Reference | 134 / 24,595 | 22.83% | +0 | 0.056482 | 0.060422 | 0.058841 | 0 |
| Repeat / Popularity | 134 / 24,595 | 22.58% | -43 | 0.058506 | 0.062129 | 0.059162 | 0 |
| Repeat / Content | 134 / 24,595 | 19.23% | -618 | 0.052329 | 0.058357 | 0.061764 | 0 |
| Repeat / Item-KNN | 134 / 24,595 | 19.79% | -609 | 0.054789 | 0.054977 | 0.051440 | 0 |
| Repeat / ALS | 134 / 24,595 | 13.35% | -1,337 | 0.036144 | 0.041734 | 0.039826 | 0 |
| Novel / Reference | 109 / 3,561 | 7.22% | +0 | 0.002759 | 0.001791 | 0.002945 | 0 |
| Novel / Popularity | 109 / 3,561 | 6.93% | -11 | 0.002407 | 0.001562 | 0.002147 | 0 |
| Novel / Content | 109 / 3,561 | 3.15% | -55 | 0.003167 | 0.002692 | 0.003868 | 0 |
| Novel / Item-KNN | 109 / 3,561 | 6.02% | -51 | 0.001556 | 0.001683 | 0.002087 | 0 |
| Novel / ALS | 109 / 3,561 | 6.13% | -29 | 0.003112 | 0.002656 | 0.003460 | 0 |

The [aggregate JSON](hybrid_retrieval_diagnostics.json) records all four arms, both protocols, every registered stratum, and complete warm, cold and all-listener ranking metrics for K=5,10,20. Read each row against the same protocol and cohort reference. Removing a source can change both which positives enter the union and how remaining ones are ranked. These descriptive results do not separate those two effects causally or authorize a different deployment candidate.

On repeat-allowed warm queries, dropping ALS removes 1,337 unique union positive pairs and reduces NDCG@10 from 0.060422 to 0.041734, the largest observed loss. Dropping native Popularity removes 43 pairs while NDCG@10 rises to 0.062129. On novel warm queries, dropping Content removes 55 pairs, the largest unique union loss, while NDCG@10 rises from 0.001791 to 0.002692. Dropping ALS reduces union positives by 29 and raises novel NDCG@10 to 0.002656. Dropping Item-KNN removes 51 novel pairs and lowers novel NDCG@10 to 0.001683. Warm rankings used zero fill positions through K=20 in every arm. The changes show that greater reach and better top-K order can diverge. They are too limited to establish a new weighting or to replace the Frozen Hybrid.
