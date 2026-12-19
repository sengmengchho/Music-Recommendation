# P06A4-H01 Frozen Hybrid retrieval diagnostics

The ordered validation ranking digest matches the approved Frozen Hybrid. It hashes list lengths, native/fill boundaries and ordered recording indices at K=20. The verified frozen mapping binds indices to recording keys. K=5 and K=10 are prefixes of the same order. Full protocol metrics, masks and positive counts match the archived validation reference. [Review and run evidence](hybrid_h01_review.md) · [Aggregate JSON](hybrid_retrieval_diagnostics.json)

## Relevance and retrieval support

| Protocol / cohort | Eligible listeners / positives | Warm catalog exclusions by history | Cold item positives excluded | Union positives | Positive fusion positives | Mean query union recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat / all | 148 / 24,872 | 0 | 11,872 | 3,327 | 3,308 | 20.67% |
| Repeat / warm | 134 / 24,595 | 0 | 10,454 | 3,327 | 3,308 | 22.83% |
| Repeat / cold | 14 / 277 | 0 | 1,418 | 0 | 0 | 0.00% |
| Novel / all | 123 / 3,838 | 21,034 | 11,872 | 165 | 163 | 6.40% |
| Novel / warm | 109 / 3,561 | 21,034 | 10,454 | 165 | 163 | 7.22% |
| Novel / cold | 14 / 277 | 0 | 1,418 | 0 | 0 | 0.00% |

The study issued 170 queries per protocol, with 22 and 47 unsupported for repeat and novel. Warm listeners are the planned paired cohort. Cold listeners have no source heads in the Frozen Hybrid and use the independent popularity fill, even though 14 have eligible positives. Cold-item exclusions count unique listener–recording pairs without a frozen catalog index. The novel history mask excludes recordings from both candidates and relevance. Union recall is the mean per-query fraction of eligible positives in the raw union. The raw and positive-fusion pair counts are separate from this macro mean.

## Source support and overlap for warm listeners

| Protocol / source | Finite positive pairs | Meaningful positive pairs | Head positives | Meaningful head positives | Exclusive candidate occurrences | Exclusive positive pairs | Pooled head recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat / Popularity | 24,595 | 24,595 | 86 | 86 | 31,938 | 43 | 0.35% |
| Repeat / Content | 24,555 | 24,555 | 1,039 | 1,039 | 32,295 | 618 | 4.22% |
| Repeat / Item-KNN | 3,885 | 3,885 | 967 | 967 | 26,673 | 609 | 3.93% |
| Repeat / ALS | 24,595 | 24,595 | 1,986 | 1,986 | 26,588 | 1,337 | 8.07% |
| Novel / Popularity | 3,561 | 3,561 | 22 | 22 | 30,549 | 11 | 0.62% |
| Novel / Content | 3,521 | 3,521 | 61 | 61 | 35,039 | 55 | 1.71% |
| Novel / Item-KNN | 415 | 415 | 61 | 61 | 29,433 | 51 | 1.71% |
| Novel / ALS | 3,561 | 3,561 | 42 | 42 | 30,395 | 29 | 1.18% |

| Warm source pair | Repeat intersections | Repeat mean Jaccard | Novel intersections | Novel mean Jaccard |
| --- | ---: | ---: | ---: | ---: |
| Popularity / Content | 101 | 0.14% | 66 | 0.09% |
| Popularity / Item-KNN | 404 | 0.59% | 909 | 1.33% |
| Popularity / ALS | 3,066 | 4.84% | 4,050 | 6.36% |
| Content / Item-KNN | 1,006 | 1.51% | 162 | 0.24% |
| Content / ALS | 2,424 | 4.06% | 87 | 0.13% |
| Item-KNN / ALS | 3,859 | 6.23% | 1,056 | 1.59% |

Pooled head recall divides in-head positive pairs by all eligible positive pairs in that warm protocol. It is a pair-weighted measure alongside the query-macro union recall. Finite scores and meaningful native support are separate. For ALS, finite score entries on zero item-factor rows are numeric defaults. A finite ALS score on a nonzero factor row is meaningful even when negative or zero. Content, Item-KNN and Popularity use positive finite scores for meaningful support. The original head retrieval still sees finite scores under its existing rules. The JSON includes all-candidate counts, outside-head positives, head default and empty counts, plus one-empty and both-empty overlap counts. On this validation replay the ALS finite and meaningful counts were identical, with zero selected default entries in either warm protocol. The synthetic default-score fixture exercised the distinction. Jaccard is averaged over queries with nonempty union. Intersections and exclusives count candidate occurrences per listener, and positives are listener–recording pairs.

## Warm positive attribution by cutoff

| Protocol / K | Oracle hit rate | Oracle recall | Native hits | Fill hits | Outside heads, no finite | Outside heads, finite but nonmeaningful | Outside heads, meaningful | Head excluded by fusion | Positive below K |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat / 5 | 85.82% | 8.02% | 38 | 0 | 0 | 0 | 21,268 | 19 | 3,270 |
| Repeat / 10 | 85.82% | 11.44% | 82 | 0 | 0 | 0 | 21,268 | 19 | 3,226 |
| Repeat / 20 | 85.82% | 15.31% | 152 | 0 | 0 | 0 | 21,268 | 19 | 3,156 |
| Novel / 5 | 45.87% | 6.89% | 2 | 0 | 0 | 0 | 3,396 | 2 | 161 |
| Novel / 10 | 45.87% | 7.13% | 2 | 0 | 0 | 0 | 3,396 | 2 | 161 |
| Novel / 20 | 45.87% | 7.21% | 7 | 0 | 0 | 0 | 3,396 | 2 | 156 |

Each pair is assigned once at each K. Native and appended fill hits take precedence, then outside-head misses are split by source support. The unchanged aggregate JSON key `outside_heads_finite_defaults_only` means finite but nonmeaningful. Misses inside the union are separated by positive fused eligibility. Oracle hit rate and recall evaluate a perfect ordering of the raw union before fill. Appended fill can recover a positive outside that union. The JSON retains the attribution and fill counts for cold and all listeners.

## Registered strata

| Diagnostic stratum | Repeat eligible listeners / pairs | Repeat union recall | Novel eligible listeners / pairs | Novel union recall |
| --- | ---: | ---: | ---: | ---: |
| short | 84 / 8,774 | 31.99% | 63 / 1,333 | 9.76% |
| long | 50 / 15,821 | 7.45% | 46 / 2,228 | 3.74% |
| meaningful heads 0 | 14 / 277 | 0.00% | 14 / 277 | 0.00% |
| meaningful heads 1 | 0 / 0 | — | 0 / 0 | — |
| meaningful heads 2 | 0 / 0 | — | 0 / 0 | — |
| meaningful heads 3 | 8 / 234 | 53.53% | 5 / 9 | 20.00% |
| meaningful heads 4 | 126 / 24,361 | 20.88% | 104 / 3,552 | 6.60% |

Short and long each identify a training-history band. The meaningful-head strata count selected source heads with at least one meaningfully scored candidate and overlap listener-cohort strata. Unsupported and zero-count strata remain visible. Segment and cold comparisons remain descriptive.
