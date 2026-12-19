# R01 · Model selection and statistical evaluation

## Fixed research question

The primary question is whether the local Hybrid recipe improves **warm repeat-allowed NDCG@10 versus local ALS** on the development suffixes. This fixed comparison avoids choosing a reference after seeing results. It is a proposed R01 decision rule for a future complete study. The one-origin pilot is descriptive only. No comparison with the deployed artifact, no historical test, no changes to previous Holm families.

## 1. Five fixed policies

Use [selected standalone parameters](../phase05_completion_report.md), [hybrid parameters](../../configs/hybrid.yaml) and [local features](feature_engineering_contract.md). Do not run grids from historical configs or use provisional defaults. Every fitted artifact, including the popularity order, must be new and origin-local if separately approved.

| Tie order | Recipe | Frozen design choice |
|---:|---|---|
| 1 | Popularity | Descending distinct prefix listeners per recording. Also the shared fallback. |
| 2 | Content | Weighted log-play profile over hashed TF-IDF rows, cosine scoring. |
| 3 | Item-KNN | Binary co-listening cosine. At least 3 listeners per item, 2 shared per edge, 20 neighbors, at most 128 sparse block rows. |
| 4 | Implicit ALS | CPU implicit 0.7.3, 32 factors, regularization 0.05, 8 iterations, seed 42, observed scale 40, estimator alpha 1. One thread is a research resource setting, distinct from historical multi-thread trials. |
| 5 | Adaptive Hybrid | adaptive_10000_minmax policy, 256 per source. At 1–10,000 distinct prior items use (0.10, 0.40, 0.10, 0.40) in table order for sources 1–4. Above 10,000 use (0.10, 0.20, 0.40, 0.30). |

For Hybrid mask before retrieval, take finite source scores with ascending catalog-index ties. Normalize each nonconstant head by (x−min)/(max−min), constant head to 1, absent contributions to zero. Renormalize weights over nonempty heads. Preserve existing availability semantics, including finite defaults. A zero-history user or no personalized head routes to popularity. Rank strictly positive fused scores over ≤1,024 union items. Each model fills remaining positions in independent local popularity order under the same mask. Distinguish native popularity from fallback usage. Never return unknown indices, duplicates or excluded keys. Short lists require catalog exhaustion or a recorded integrity failure.

## 2. Chronological decision

- Freeze all five recipes before W1. Only the validation segment of the current origin may produce a **shadow selection**. The validation leader maximizes unrounded repeat-allowed NDCG@10 on matched eligible warm queries, ties by table order. This warm-only research decision differs from the historical all-eligible deployment rule. It changes neither the fixed primary comparison nor any fitted parameters.
- Require support, policy parity checks, valid resource receipts and comparable masks for every arm before recording the leader. Otherwise report no decision. Persist five validation scores and a digest-bound decision before releasing any suffix scoring capability. No reselection, parameter updates, history refresh or refit. Score all five on an authorized suffix and label the selected-policy result separately as descriptive.
- Run origins in ascending order. W1 suffix becomes W2 validation. Never pool future validation for an earlier decision. No manual adaptations between origins, no use of a later outcome to select a preferred window, and no substitution if an arm fails. Prior historical selection used later dates. This is a fixed-recipe retrospective analysis even if the runtime has perfect isolation.

## 3. Denominators and metrics

One observation per active listener per segment. Map all arms to the same origin-local eligible catalog and binary positives. Verify identities and hashes before comparisons. Report warm and cold listeners crossed with available and unavailable items, total queries, positive pairs, ineligible positives, empty relevance, popularity fallback any/full/positions and native/fallback hits. Require ≥100 distinct paired eligible listeners and ≥100 unique eligible listener–recording pairs **for each required protocol, origin and decision segment**. No pooling to meet floors. Smaller groups are descriptive with suppression. No cold-item claims. The additional ≥30 eligible cold-item condition cannot be met under a fixed training catalog.

At K = 5, 10, 20 let h be hits, P distinct eligible positives, and r the 1-based hit ranks. Precision = h/K, Recall = h/P, Hit Rate = 1[h>0], DCG = Σ 1/log₂(1+r), normalized by DCG of ranks 1 through min(P,K). AP = Σ precision at each hit / min(P,K). Average AP gives MAP. Empty relevance stays outside accuracy means. Use per-listener macro means for each segment. A supported query with no recommendations contributes zero accuracy. User coverage counts nonempty lists among all queries. Catalog coverage divides unique recommended items by the union of eligible sets, with full-catalog coverage alongside. Report tail positions, distinct known artist credits and matching-credit pair share with known-position and known-pair denominators. Whole credits cannot establish primary-artist diversity. No November 29 outcomes in these windows.

## 4. Repeated listeners and decision uncertainty

The following is a prospective analysis specification, not an executed test.

1. For each endpoint take paired per-listener differences on each eligible suffix. Report each origin separately. For the combined estimand average the differences over eligible origins within each listener, then average across distinct listeners with equal weight. Report query-weighted means separately. Do not mix validation rows into suffixes. Cluster by stable listener across windows. The paired reference mean for thresholds uses the identical sample and weights.
2. Use first eligible origin as the fixed stratum for each listener. Within each stratum resample whole listener clusters with replacement to the observed stratum size. Use 10,000 draws with PCG64 seed 42, sorted listener order and linear percentile endpoints at 2.5% and 97.5%. Use the 5th percentile for one-sided non-inferiority. Keep all records for each sampled listener together.
3. Test the single prespecified superiority contrast by 100,000 paired sign flips, fresh PCG64 seed 42. One sign per listener across all windows, preserving strata. One-sided p = (1 + count of null statistics ≥ observed mean)/(100001), conditional on exchangeability under the null. Holm at 0.05 over the single primary contrast is unchanged. No extra winners or protocol tests. All other contrasts descriptive.
4. Require ≥0.0005 absolute and ≥5% relative primary gain (absolute only at zero reference), positive two-sided lower endpoint and adjusted p ≤0.05. For both repeat-allowed and novel NDCG@10 require one-sided lower bound strictly above −min(5% of reference, cap), cap 0.002 repeat or 0.001 novel. At zero require a nonnegative lower bound. Report adverse window results, support, fallback, tail and coverage changes even if the pooled screen passes. No deployment rule changes.
5. Missing support, collapsed intervals, conflicting decisions between the first and second 5,000 bootstrap replicates, nonexchangeability or unverified power leave inference inconclusive. No retrospective power claim. Before confirmatory use, independently justify a meaningful alternative, listener variance, dependence, attrition, power target and untouched support. Three overlapping windows cannot reliably estimate common calendar shocks. Report leave-one-origin-out sensitivity and, if sufficiently supported, omit each UTC outcome day in turn and recompute eligibility and metrics. Do not interpret those deletions as independent trials.

The [accepted evaluation plan](../phase06a/evaluation_plan.md) still governs any claims. A later controlled serving benchmark would have to check the 10% comparative p95 and peak-RSS guardrails separately. The pilot cannot establish these.
