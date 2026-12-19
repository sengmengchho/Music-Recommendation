# P06A4-H03 weighted reciprocal rank fusion

**Decision** — Weighted RRF60 passed the preliminary validation quality gate. Both arms used the identical 256-head inputs, verified by ordered source-ID/score and raw union digests for each protocol. The frozen control matched the archived ordered ranking and fallback boundaries and full protocol aggregates before any H03 fusion. The single change was the score contribution from each present source item. It is normalized source weight × 61/(60 + one-based rank). Source masks, ordering on ties, availability weights, short/long threshold and popularity fill stayed fixed. [Registered methods](hybrid_h03_experiment_registry.md) · [Aggregate JSON](hybrid_h03_results.json)

## Paired quality and statistical family

| Warm paired NDCG@10 | Min-max | RRF60 | Δ | 95% paired CI | One-sided 95% lower | Allowed NI floor (−margin) | NI pass |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed | 0.060422 | 0.072702 | 0.012280 | [0.001589, 0.024322] | 0.003034 | −0.002000 | Yes |
| Novel | 0.001791 | 0.004711 | 0.002920 | [-0.000173, 0.007332] | 0.000064 | −0.000090 | Yes |

Warm repeat-allowed NDCG@10 changed by **+0.012280 (+20.32%)**. The registered point-estimate hurdle was 0.003021, with a separate requirement for a positive two-sided lower confidence endpoint and provisional Holm significance under the [registered decision rule](hybrid_h03_experiment_registry.md#single-contrast-and-decision). The observed repeat gain passed the point-estimate hurdle. Its lower interval endpoint, 0.001589, remains below 0.003021, so the interval does not establish an underlying gain at least as large as the hurdle. The novel interval includes zero and supports the registered NI decision without establishing superiority. Both warm cohorts exceeded the 100 paired listeners and 100 eligible positive-pair floors. Non-inferiority requires the one-sided lower bound to stay at or above the negative margin. The registered margin is the smaller of 5% of the warm reference or 0.002 repeat / 0.001 novel. This establishes the registered NI result rather than equivalence. Paired listener-level percentile intervals use 10,000 band-stratified bootstrap draws, seed 42. The primary one-sided paired permutation uses fixed history bands, 100,000 sign-flip draws, seed 42, and add-one correction. No novel superiority p-value was registered.

| Primary warm repeat NDCG@10 hypothesis | Raw or placeholder p | Provisional Holm p |
| --- | --- | --- |
| H02 | 0.00843992 | 0.02531975 |
| H03 | 0.01679983 | 0.03359966 |
| H04 | 1.00000000 | 1.00000000 |

H02's raw p-value was read from the preserved aggregate. H03 raw p=0.01679983 is for the warm repeat primary endpoint. The table updates the family provisionally; H04 p=1 is a placeholder for an unexecuted comparison. It does not rewrite H02's result or decision rule. The 512-head configuration stays experimental with prior confidence, diversity and serving evidence intact. Novel and other secondary summaries are development evidence. The archived Phase 06 adaptive reciprocal-rank trial used 1/r (all-listener NDCG@10 0.039416 repeat and 0.003078 novel). It is descriptive context for the separate RRF60 formula. No fresh untouched holdout or historical test was scored. [Archived validation comparison](../phase06_hybrid_validation.json)

## Cohorts, fixed retrieval and positive fusion

| Protocol / cohort | Eligible listeners / pairs | Common union positive pairs | Min-max / RRF60 positive-fusion pairs | Min-max NDCG@10 | RRF60 NDCG@10 |
| --- | --- | --- | --- | --- | --- |
| Repeat-allowed / all | 148 / 24,872 | 3,327 | 3,308 / 3,327 | 0.054706 | 0.065825 |
| Repeat-allowed / cold | 14 / 277 | 0 | 0 / 0 | 0.000000 | 0.000000 |
| Repeat-allowed / constant head | 0 / 0 | 0 | 0 / 0 | — | — |
| Repeat-allowed / long | 50 / 15,821 | 763 | 755 / 763 | 0.019721 | 0.028747 |
| Repeat-allowed / short | 84 / 8,774 | 2,564 | 2,553 / 2,564 | 0.084648 | 0.098865 |
| Repeat-allowed / warm | 134 / 24,595 | 3,327 | 3,308 / 3,327 | 0.060422 | 0.072702 |
| Novel / all | 123 / 3,838 | 165 | 163 / 165 | 0.001587 | 0.004175 |
| Novel / cold | 14 / 277 | 0 | 0 / 0 | 0.000000 | 0.000000 |
| Novel / constant head | 0 / 0 | 0 | 0 / 0 | — | — |
| Novel / long | 46 / 2,228 | 64 | 63 / 64 | 0.001851 | 0.001440 |
| Novel / short | 63 / 1,333 | 101 | 100 / 101 | 0.001747 | 0.007099 |
| Novel / warm | 109 / 3,561 | 165 | 163 / 165 | 0.001791 | 0.004711 |

Raw union recall and oracle reach do not change when fusion changes. The JSON reports oracle Hit Rate and Recall at all K, positive-fusion recall, unsupported/ineligible counts and meaningful versus finite-nonmeaningful-only head positives. The finite score policy remains frozen. Constant-head strata contain queries with at least one nonempty flat score head after the protocol mask. Their within-source tie order is the unchanged catalog index. Cold, history-band and constant-head summaries are descriptive. Validation relevance was used at the registered listener-query level. UTC-day inference was not added.

## Warm ranked outcomes

| Protocol / arm | K | Precision | Recall | NDCG | MAP | Hit Rate | Native hits | Fill hits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed / Min-max | 5 | 0.056716 | 0.005070 | 0.056482 | 0.043458 | 0.134328 | 38 | 0 |
| Repeat-allowed / Min-max | 10 | 0.061194 | 0.008879 | 0.060422 | 0.039239 | 0.223881 | 82 | 0 |
| Repeat-allowed / Min-max | 20 | 0.056716 | 0.014545 | 0.058841 | 0.032007 | 0.298507 | 152 | 0 |
| Repeat-allowed / RRF60 | 5 | 0.073134 | 0.005635 | 0.072905 | 0.054826 | 0.171642 | 49 | 0 |
| Repeat-allowed / RRF60 | 10 | 0.071642 | 0.009092 | 0.072702 | 0.046021 | 0.268657 | 96 | 0 |
| Repeat-allowed / RRF60 | 20 | 0.066791 | 0.016178 | 0.070571 | 0.039049 | 0.343284 | 179 | 0 |
| Novel / Min-max | 5 | 0.003670 | 0.000942 | 0.002759 | 0.000979 | 0.018349 | 2 | 0 |
| Novel / Min-max | 10 | 0.001835 | 0.000942 | 0.001791 | 0.000489 | 0.018349 | 2 | 0 |
| Novel / Min-max | 20 | 0.003211 | 0.002438 | 0.002945 | 0.000470 | 0.055046 | 7 | 0 |
| Novel / RRF60 | 5 | 0.003670 | 0.000522 | 0.004315 | 0.002202 | 0.018349 | 2 | 0 |
| Novel / RRF60 | 10 | 0.004587 | 0.001705 | 0.004711 | 0.001600 | 0.036697 | 5 | 0 |
| Novel / RRF60 | 20 | 0.003670 | 0.002650 | 0.004145 | 0.000920 | 0.064220 | 8 | 0 |

Precision, Recall, NDCG, MAP and Hit Rate are eligible listener means. Hits count unique positive recording pairs. Native and appended fallback hits are separate. Cold, short, long, all and constant-head groups have complete per-arm K tables in the JSON.

| Warm protocol | K | Entered | Exited | Moved up | Moved down | Same position |
| --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed | 5 | 23 | 12 | 6 | 7 | 13 |
| Repeat-allowed | 10 | 33 | 19 | 26 | 18 | 19 |
| Repeat-allowed | 20 | 53 | 26 | 57 | 43 | 26 |
| Novel | 5 | 1 | 1 | 1 | 0 | 0 |
| Novel | 10 | 3 | 0 | 1 | 1 | 0 |
| Novel | 20 | 2 | 1 | 3 | 3 | 0 |

Each row compares the relevant top-K items within the same query and protocol. Entered and exited are disjoint. Items in both lists are moved up, moved down or unchanged by position.

## Warm coverage and artist diversity

| Protocol / arm | K | User coverage | Eligible-catalog coverage | Long-tail share | Mean distinct artist credits | Known-credit share | Same-credit pair share |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat-allowed / Min-max | 5 | 100.000% | 0.044% | 26.232% | 3.166667 | 100.000% | 34.638% |
| Repeat-allowed / Min-max | 10 | 100.000% | 0.087% | 27.899% | 5.304348 | 100.000% | 35.684% |
| Repeat-allowed / Min-max | 20 | 100.000% | 0.171% | 30.833% | 9.260870 | 100.000% | 34.176% |
| Repeat-allowed / RRF60 | 5 | 100.000% | 0.044% | 12.174% | 3.253623 | 100.000% | 33.261% |
| Repeat-allowed / RRF60 | 10 | 100.000% | 0.083% | 14.348% | 5.898551 | 100.000% | 27.504% |
| Repeat-allowed / RRF60 | 20 | 100.000% | 0.162% | 17.935% | 10.934783 | 100.000% | 22.071% |
| Novel / Min-max | 5 | 100.000% | 0.046% | 29.275% | 3.702899 | 100.000% | 21.377% |
| Novel / Min-max | 10 | 100.000% | 0.088% | 30.435% | 6.297101 | 100.000% | 24.525% |
| Novel / Min-max | 20 | 100.000% | 0.170% | 31.341% | 11.275362 | 100.000% | 24.477% |
| Novel / RRF60 | 5 | 100.000% | 0.041% | 15.942% | 4.123188 | 100.000% | 11.449% |
| Novel / RRF60 | 10 | 100.000% | 0.081% | 20.580% | 7.239130 | 100.000% | 11.256% |
| Novel / RRF60 | 20 | 100.000% | 0.160% | 22.609% | 12.891304 | 100.000% | 11.354% |

User coverage spans all issued queries. The JSON includes full-catalog coverage alongside the cohort's protocol-eligible union coverage. Long-tail defines the lowest 80% by raw training play count with index ties. Artist diversity uses normalized whole display credits as a proxy. Report known-credit support and same-credit pair share before drawing conclusions about artist identities.

## Adverse results and trade-offs

Warm long-tail share at 10 fell from 27.899% to 14.348% for repeat and from 30.435% to 20.580% for novel. Warm eligible-catalog coverage at 10 also fell, from 0.087% to 0.083% for repeat and 0.088% to 0.081% for novel. Mean distinct artist credits rose and same-credit pairs fell in both protocols, so broader credit diversity coincided with less long-tail exposure. Novel warm Recall@5 slipped from 0.000942 to 0.000522. Novel long-history NDCG@10 fell from 0.001851 to 0.001440 in the descriptive cohort. Repeat long-tail share at K=20 fell from 30.833% to 17.935% and eligible-catalog coverage from 0.171% to 0.162%. Novel long-tail share at K=20 fell from 31.341% to 22.609%. The 14 eligible cold listeners per protocol contributed 277 in-catalog positives, an empty personalized candidate union and zero observed fallback hits through K=20. The cohort is descriptive and cannot establish cold-start effectiveness. No eligible constant-head queries were observed, so constant-head behavior was verified only on fixtures.

## Resources and disposition

The registered validation run took **52.722 s**, peaked at **748,512 KiB RSS**, recorded **0** new swap-out pages, and wrote a 94,479-byte owner-only aggregate. Batch timing gives no comparable serving evidence. The original 256 deployment and H02 experimental eligibility are unchanged. The [serving benchmark authorization request](hybrid_h03_serving_benchmark_authorization_request.md) awaits a separate decision. No H04, combined candidate, extra weights, serving or deployment run occurred. [Independent reviews and commands](hybrid_h03_review.md)
