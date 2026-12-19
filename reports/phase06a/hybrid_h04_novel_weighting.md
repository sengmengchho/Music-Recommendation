# P06A4-H04 novel adaptive weighting

H04 **did not pass the preliminary quality gate**. Both arms used frozen 256-head min-max retrieval and identical source-head and raw-union digests. Archived control parity passed before candidate scoring. All repeat-allowed IDs, order, fallback boundaries and aggregate metrics matched exactly. H04 changes only the novel Item-KNN/ALS weight split. [Registry](hybrid_h04_experiment_registry.md) · [Aggregate JSON](hybrid_h04_results.json)

## Paired inference and final Holm family

| Protocol | Control NDCG@10 | Candidate NDCG@10 | Change | Paired 95% CI | One-sided lower | Allowed NI floor | NI pass |
| --- | --- | --- | --- | --- | --- | --- | --- |
| novel | 0.001791 | 0.001993 | 0.000202 | [-0.000871, 0.001479] | -0.000581 | -0.000090 | False |
| repeat_allowed | 0.060422 | 0.060422 | 0.000000 | [0.000000, 0.000000] | 0.000000 | -0.002000 | True |

Warm novel was the registered primary. Its point-estimate hurdle was 0.000500, with a separate positive two-sided confidence lower endpoint and Holm-adjusted p ≤ 0.05. Both protocols apply NI as lower bound ≥ negative margin. Repeat NI is a parity control because H04 leaves repeat scoring unchanged. The intervals use 10,000 listener-level stratified percentile draws. The primary uses 100,000 paired sign flips with add-one correction. Both use seed 42 and the registered history bands. [Registered decision rule](hybrid_h04_experiment_registry.md)

| Hypothesis / primary protocol | Raw p | Final Holm p | Reject at 0.05 |
| --- | --- | --- | --- |
| H02 / repeat | 0.00843992 | 0.02531975 | True |
| H03 / repeat | 0.01679983 | 0.03359966 | True |
| H04 / novel | 0.49878501 | 0.49878501 | False |

H02 and H03 raw values came from their preserved aggregates. Finalization leaves their archived provisional records and decision rules intact. Validation uses the shared development split. It supplies no independent holdout confirmation.

The relative primary estimate was +11.31% from a small base. The +0.000202 absolute gain missed the 0.000500 hurdle, the interval included zero, and novel failed its non-inferiority bound. H04 therefore does not advance to serving. H02 and H03 remain experimental candidates. Their archived confidence lower endpoints, adverse diversity results and independent findings remain in their respective records. [H02 validation](hybrid_h02_head_expansion.md) · [H03 validation](hybrid_h03_rank_fusion.md)

## Common retrieval and positive fusion

| Protocol | Cohort | Eligible listeners | Eligible pairs | Raw union positives | Control positive fusion | H04 positive fusion | Control NDCG@10 | H04 NDCG@10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| novel | all | 123 | 3838 | 165 | 163 | 163 | 0.001587 | 0.001766 |
| novel | cold | 14 | 277 | 0 | 0 | 0 | 0.000000 | 0.000000 |
| novel | constant_head | 0 | 0 | 0 | 0 | 0 | — | — |
| novel | long | 46 | 2228 | 64 | 63 | 63 | 0.001851 | 0.003019 |
| novel | short | 63 | 1333 | 101 | 100 | 100 | 0.001747 | 0.001244 |
| novel | warm | 109 | 3561 | 165 | 163 | 163 | 0.001791 | 0.001993 |
| repeat_allowed | all | 148 | 24872 | 3327 | 3308 | 3308 | 0.054706 | 0.054706 |
| repeat_allowed | cold | 14 | 277 | 0 | 0 | 0 | 0.000000 | 0.000000 |
| repeat_allowed | constant_head | 0 | 0 | 0 | 0 | 0 | — | — |
| repeat_allowed | long | 50 | 15821 | 763 | 755 | 755 | 0.019721 | 0.019721 |
| repeat_allowed | short | 84 | 8774 | 2564 | 2553 | 2553 | 0.084648 | 0.084648 |
| repeat_allowed | warm | 134 | 24595 | 3327 | 3308 | 3308 | 0.060422 | 0.060422 |

Cold, history-band and constant-head subsets are descriptive. The JSON preserves all per-cohort ranking metrics, counts, coverage, known artist-credit support, oracle reach and relevant-item rank changes. Artist metrics use normalized whole artist credits. Tail uses the lowest 80% of training play counts with index ties. Coverage and shares in the following table are fractions.

## Warm outcomes

| Protocol | Arm | K | Precision | Recall | NDCG | MAP | Hit rate | Native hits | Fallback hits | Catalog coverage | Long-tail share | Distinct credits/list | Same-credit pairs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| novel | control_minmax | 5 | 0.003670 | 0.000942 | 0.002759 | 0.000979 | 0.018349 | 2 | 0 | 0.000456 | 0.292754 | 3.702899 | 0.213768 |
| novel | control_minmax | 10 | 0.001835 | 0.000942 | 0.001791 | 0.000489 | 0.018349 | 2 | 0 | 0.000881 | 0.304348 | 6.297101 | 0.245250 |
| novel | control_minmax | 20 | 0.003211 | 0.002438 | 0.002945 | 0.000470 | 0.055046 | 7 | 0 | 0.001697 | 0.313406 | 11.275362 | 0.244775 |
| novel | candidate_novel_transfer | 5 | 0.001835 | 0.000655 | 0.001963 | 0.000917 | 0.009174 | 1 | 0 | 0.000478 | 0.439130 | 2.905797 | 0.442754 |
| novel | candidate_novel_transfer | 10 | 0.001835 | 0.000942 | 0.001993 | 0.000612 | 0.018349 | 2 | 0 | 0.000933 | 0.418116 | 5.144928 | 0.390821 |
| novel | candidate_novel_transfer | 20 | 0.002294 | 0.002055 | 0.002546 | 0.000541 | 0.036697 | 5 | 0 | 0.001806 | 0.402899 | 9.565217 | 0.353051 |
| repeat_allowed | control_minmax | 5 | 0.056716 | 0.005070 | 0.056482 | 0.043458 | 0.134328 | 38 | 0 | 0.000442 | 0.262319 | 3.166667 | 0.346377 |
| repeat_allowed | control_minmax | 10 | 0.061194 | 0.008879 | 0.060422 | 0.039239 | 0.223881 | 82 | 0 | 0.000870 | 0.278986 | 5.304348 | 0.356844 |
| repeat_allowed | control_minmax | 20 | 0.056716 | 0.014545 | 0.058841 | 0.032007 | 0.298507 | 152 | 0 | 0.001712 | 0.308333 | 9.260870 | 0.341762 |
| repeat_allowed | candidate_novel_transfer | 5 | 0.056716 | 0.005070 | 0.056482 | 0.043458 | 0.134328 | 38 | 0 | 0.000442 | 0.262319 | 3.166667 | 0.346377 |
| repeat_allowed | candidate_novel_transfer | 10 | 0.061194 | 0.008879 | 0.060422 | 0.039239 | 0.223881 | 82 | 0 | 0.000870 | 0.278986 | 5.304348 | 0.356844 |
| repeat_allowed | candidate_novel_transfer | 20 | 0.056716 | 0.014545 | 0.058841 | 0.032007 | 0.298507 | 152 | 0 | 0.001712 | 0.308333 | 9.260870 | 0.341762 |

Warm novel retrieval and positive-fusion reach were identical. At K=10 both arms recorded two native hits and zero fallback hits. At K=20 native hits fell from seven to five. Warm novel K=20 long-tail share increased from 31.34% to 40.29% and catalog coverage rose from 0.170% to 0.181%, while distinct artist credits per list fell from 11.28 to 9.57 and the same-credit pair share rose from 24.48% to 35.31%. These coverage and artist-credit measures describe different outcomes. Short- and long-history cohorts moved in opposite directions at K=10 and each fell below the 100-listener floor. Each cold protocol included 14 eligible listeners and 277 eligible positives, with zero raw-union positives and zero observed hits. No cold-start effectiveness claim is supported.

Precision uses the cutoff as denominator. Per-list recall is the count of distinct eligible hits divided by that listener’s eligible positive count. Reported recall averages this fraction over eligible listeners. Raw-union and positive-fusion recall use the same listener-level averaging. Binary NDCG discounts rank by inverse log and normalizes to ideal DCG. MAP averages per-list precision at relevant positions divided by the lesser of K and the eligible positive count. Hit rate is the proportion of eligible listeners with at least one hit. Ranking averages use eligible listeners. User coverage and exposure describe issued queries, and catalog coverage uses the eligible catalog union. Native hits precede the independent popularity-fill boundary. Validation has no eligible independent holdout and no historical burst-day evaluation was run. [Accepted evaluation protocol](evaluation_plan.md)

## Resources and review

The single run took 51.689 s, with 749,388 KiB peak RSS, 0 new swap-out pages and 94,479 private output bytes. Batch runtime does not establish serving guardrails. Deployment uses frozen 256-head min-max. [Review record](hybrid_h04_review.md)
