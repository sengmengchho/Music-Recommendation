# Phase 06 pre-test freeze review

**Status** — P06.1–P06.3 verified. Test scoring is frozen. P06.4–P06.7 await separate owner authorization of this lock.

## Validation comparison

Twelve trials compared fixed and history-adaptive weights, min-max and reciprocal-rank normalization, and candidate head limits of 128 and 256. All trials reused the approved Phase 05 models and the same frozen 170 validation queries. The full 1,369,130-item training catalog remains eligible, subject to each protocol's history mask. The hybrid combines only its eligible source heads and fills through the same approved popularity order. The comparison has 148 eligible and 22 unsupported repeat-allowed queries, and 123 eligible and 47 unsupported novel queries.

| Model | Repeat-allowed NDCG@10 | Novel NDCG@10 |
| --- | --- | --- |
| Popularity | 0.007874 | 0.003959 |
| Content-based | 0.034337 | 0.000637 |
| Item-KNN | 0.035164 | 0.006068 |
| Implicit ALS | 0.049157 | 0.001459 |
| Selected adaptive hybrid | 0.054706 | 0.001587 |

The primary validation metric selected **adaptive_10000_minmax**, ahead of the strongest fixed hybrid (**0.048049**) on repeat-allowed NDCG@10. The best novel hybrid trial was **weighted_equal_minmax** at **0.007047**. The selected policy ranks below that trial and Item-KNN on novel validation. The primary selection criterion remains unchanged.

In popularity, content, Item-KNN, ALS order, the selected weights are **[0.1, 0.4, 0.1, 0.4]** for histories of 1–10,000 training items, and **[0.1, 0.2, 0.4, 0.3]** for longer histories. Its min-max union uses up to **256** scores per source. Empty histories or absent personalized scores use popularity fallback. The short-history policy applied to 88 warm validation queries. Neither archived reach nor play-count popularity produced a hit at 10 among the 14 eligible cold validation queries. The shared Phase 05 fallback stays fixed. Unsupported cases and missing item coverage remain visible in the aggregate JSON.

| Protocol | K | Precision | Recall | NDCG | MAP | Hit Rate | Catalog coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| repeat_allowed | 5 | 0.051351 | 0.004591 | 0.051139 | 0.039347 | 0.121622 | 0.0444% |
| repeat_allowed | 10 | 0.055405 | 0.008039 | 0.054706 | 0.035527 | 0.202703 | 0.0872% |
| repeat_allowed | 20 | 0.051351 | 0.013169 | 0.053275 | 0.028980 | 0.270270 | 0.1713% |
| novel | 5 | 0.003252 | 0.000835 | 0.002445 | 0.000867 | 0.016260 | 0.0456% |
| novel | 10 | 0.001626 | 0.000835 | 0.001587 | 0.000434 | 0.016260 | 0.0882% |
| novel | 20 | 0.002846 | 0.002161 | 0.002610 | 0.000416 | 0.048780 | 0.1697% |

[All trials and cohort metrics](phase06_hybrid_validation.json) · [Frozen standalone comparison](phase05_model_comparison.json) · [Hybrid notebook](../notebooks/08_hybrid_recommendation.ipynb) · [Fusion and fallback contract](../docs/phase06_hybrid_contract.md)

## Frozen evaluation contract

[Evaluation lock](phase06_evaluation_lock.json), SHA-256 `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472`. It pins all five model configurations, the four standalone manifests and payload hashes, the selected hybrid artifacts, the approved split and feature manifests, protocol source hashes, and the expected test query and relevance digests declared in Phase 04. The expected test digests come from the upstream manifest. P06.4 must verify the actual test inputs against them after owner authorization and before scoring.

Both ranking protocols use the same fixed training history, deterministic index ties and catalog eligibility as validation. Test reporting preserves warm/cold listener and item counts, unsupported queries, fallback and separate November 29 UTC and outside-burst slices. The lock also fixes user/catalog coverage, long-tail exposure, latency and the deployment selection rule. Deployment order uses repeat-allowed validation NDCG@10 among verified CPU models, then lower recorded validation p95 latency, then fixed model order.

## Verification and outstanding risks

- Builder checks passed for P06.1–P06.3. The full WSL CPython 3.12.9 regression collected **145 tests** and passed **145 in 38.29 seconds**, with zero failures or skips.
- Live and cached selected hybrid rankings matched. The run took **86.06 seconds**, with **715.96 MiB** peak RSS and **3,295,296 bytes** in cached head arrays. Selected live p95 was **231.96 ms** per query for both protocols, including retrieval. The notebook ran in **9.76 seconds** with no saved outputs.
- **Independent pre-test review — PASS.** The reviewer carried out read-only WSL checks of the lock digest and pinned evidence, all twelve trials and shared denominators, and selected live versus archived ranking identity. There were no confirmed P0–P3 findings in this scope. The full regression is builder evidence.
- **R-005 / R-006:** The November 29 concentration, severe test cold start, and small validation cohort still limit interpretation. Keep all test slices and metric denominators visible.
- **R-003 / R-007:** Provenance, consent and redistribution are unresolved release constraints. Model and row-level artifacts remain in private WSL storage. The freeze review uses aggregate evidence.

**Owner decision requested** — Approve the locked hybrid configuration and evaluation protocol, and separately authorize test scoring under this lock before P06.4.
