# R02-A · Additive W1 decision supplement

Owner accepted [R01](../r01_protocol.md) and its Codex builder evidence. R01 manifest SHA-256 `383e43c5f3773dab2109aba2c4048ed767c1ba232a4531be1985391015bc26a4` remains unchanged. The [registered decisions](../r01_registry.md) remain binding. This supplement does not reopen prior experiments.

## 1. Boundary convention

The [accepted evaluation plan](../../../phase06a/evaluation_plan.md) sets one-sided 95% lower bounds and margins. Its text does not explicitly specify the equality operator at positive reference. Historical [H02](../../../../src/evaluation/hybrid_h02.py) and [D02](../../../../experiments/discovery_e01/verify.py) accepted equality. R01 explicitly uses **strict** comparison for a positive reference. Keep lower > −min(0.05 × reference, cap), with cap 0.002 repeat-allowed and 0.001 novel. At reference zero require lower ≥ 0. A positive-reference tie therefore fails R01 even if it passed the historical convention. Never reclassify prior decisions. Exact synthetic boundary checks cover both caps and zero. No W1 non-inferiority conclusion can be drawn from this pilot.

## 2. Timing

At midnight UTC, A = 2026-09-22, B = 2026-10-06, C = 2026-10-20. The original training file totals 6,549,970 events. Its W1 accounting is 6,378,617 prefix + 56,596 validation + 55,966 development evaluation + 58,791 outside. Prefix expectations are 168 listeners, 1,341,551 recordings, 1,595,351 unique pairs. S01’s additional 60,025 outside rows came from the original validation file. They need no access.

Event time uses t < A, A ≤ t < B, B ≤ t < C, outside thereafter. Validation cannot update the prefix for evaluation. In strict availability mode require a known observed timestamp ≥ event time. A prefix record must have been observed before A. Late records are excluded, never reassigned. Labels in each later period must have arrived before its exclusive end. Missing or inconsistent arrival times fail strict mode. A late observed record never changes an earlier snapshot. Actual availability cannot be certified from the prepared inputs. Do not silently treat event time as arrival time. Strict mode on future data requires a new support reconciliation.

## 3. Terminology and contamination

Repeat-allowed includes previously heard and novel eligible items. Strict repeat-only is the intersection with training history and is a descriptive subset. Novel excludes history in both candidates and relevance. Never report repeat-only counts as repeat-allowed. All arms use the same unique positives, unknown masks and warm/cold groups. A zero-positive query remains in availability accounting. Eligibility floors apply separately by protocol. Validation shadow selection uses warm repeat-allowed NDCG@10, then registered arm order. This differs from historical all-eligible selection. The old November 3–16 validation period informed recipes after W1 ended. W1 was itself in historical training. Any future W1 comparison is retrospective development evidence, with no independent performance or power claim.

## 4. Configuration reconciliation

The [approved lock](../../../phase06_evaluation_lock.json) and all four Phase 05 selected_configuration objects agree. The selected recipes supersede search defaults in models.yaml. [Integration code](../../../../experiments/rolling_r02a/a2.py) uses these existing paths.

| Component | Source and decision |
|---|---|
| Popularity | [Distinct-listener scores](../../../../src/models/popularity.py), minimum one play, descending with index ties. |
| Content | [Field-specific hashing](../../../../src/features/content.py), 50,000 buckets, 1–2 grams, DF 2 to 95%, prefix-only IDF and L2 normalization. Log-play profile cosine. |
| Item-KNN | [Binary co-listening graph](../../../../src/models/item_knn.py), item minimum 3, shared minimum 2, 128-row blocks, no shrinkage. Build up to 50 then truncate to selected 20. Log-play histories for scoring. |
| ALS | [Confidence helper and scorer](../../../../src/models/als.py), float32 CPU implicit 0.7.3, CG, 32 factors, regularization 0.05, eight iterations, seed 42. Observed confidence 1 + 40 log1p(count), estimator alpha 1. Historical four threads overridden to one as registered. |
| Hybrid | [Fusion](../../../../src/models/hybrid.py) with 256-item source heads, min-max, adaptive_10000_minmax. At 1–10,000 distinct prefix keys use (0.10,0.40,0.10,0.40), above use (0.10,0.20,0.40,0.30). Empty history and missing personalized sources retain popularity fallback. |

The integrated tests exercise actual functions with a 39-item artificial catalog. They cannot stress the 256 truncation boundary, establish large-catalog speed, or reproduce private production artifacts. All model settings are frozen research choices. No H02/H03/H04 alternatives, W2 or W3-roll are executed.
