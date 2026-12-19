# D02 · Novel discovery validation

15 December 2026 · **Failed preliminary quality gate against both references.** The single authorized run is consumed. No serving request. Keep adaptive_10000_minmax at 256 and retain H02 and H03 as experiments.

The combined policy reached **3 of 109** warm eligible listeners with a novel hit at ten. Frozen reached 2 and Item-KNN reached 6. The gain of one listener over Frozen came with a confidence interval for the NDCG difference spanning zero. The combined policy fell below Item-KNN on all three discovery outcomes and missed novel non-inferiority. The repeat-allowed improvement cannot compensate under the [registered rule](novel_discovery_experiment_registry.md).

[Verified aggregate](novel_discovery_d02_results.json) · [Run record](novel_discovery_d02_run_record.json) · [Approval](novel_discovery_d02_e01_live_approval.json) · [Independent review](novel_discovery_d02_review.md)

## Primary inference

The two required contrasts use warm novel NDCG@10. Each needs at least 100 paired listeners and 100 eligible pairs, gain ≥ max(0.0005, 5% of reference), a positive two-sided 95% lower endpoint, Holm p ≤ 0.05, strictly higher novel Hit Rate and Recall at ten and non-inferiority on both protocols. Equal listener weight, 10,000 paired percentile bootstrap replicates within fixed training-history bands and 100,000 one-sided paired sign flips with add-one correction use seed 42. Holm covers only D-F and D-K. The H02–H04 family stays closed. Results below use rounded display values and full precision for decisions.

| Reference | Protocol | Reference mean | Combined | Δ | Relative | Paired 95% CI | One-sided lower | NI floor | NI pass |
|---|---|---|---|---|---|---|---|---|---|
| Frozen | repeat_allowed | 0.06042165 | 0.07633688 | 0.01591523 | 26.34% | 0.00461945 to 0.02843556 | 0.00624007 | -0.00200000 | True |
| Frozen | novel | 0.00179072 | 0.00423882 | 0.00244810 | 136.71% | -0.00012376 to 0.00674880 | -0.00006188 | -0.00008954 | True |
| Item-KNN | repeat_allowed | 0.03883758 | 0.07633688 | 0.03749930 | 96.55% | 0.01196206 to 0.06507994 | 0.01558069 | -0.00194188 | True |
| Item-KNN | novel | 0.00684743 | 0.00423882 | -0.00260861 | -38.10% | -0.00906162 to 0.00506090 | -0.00803346 | -0.00034237 | False |

| Novel reference | Raw p | Holm p | Gain pass | Positive lower | HR and recall pass | Overall |
|---|---|---|---|---|---|---|
| Frozen | 0.24959750 | 0.49919501 | True | False | True | Fail |
| Item-KNN | 0.74320257 | 0.74320257 | False | False | False | Fail |

## Support and limitations

Each listener contributes one query. Accuracy averages eligible listeners. Unsupported queries still count for coverage, exposure and fallback. History bands split at ≤10,000 distinct training items versus above. Bands and cold results are descriptive. Cold-item positives are excluded from the fixed catalog and repeated across protocol rows. Avoid summing them across protocols.

| Protocol | Group | Queries | Eligible | Unsupported | Eligible pairs | Excluded cold pairs | Combined hit listeners @10 |
|---|---|---|---|---|---|---|---|
| novel | all | 170 | 123 | 47 | 3838 | 11872 | 3 |
| novel | warm | 138 | 109 | 29 | 3561 | 10454 | 3 |
| novel | cold | 32 | 14 | 18 | 277 | 1418 | 0 |
| novel | short | 88 | 63 | 25 | 1333 | 3835 | 2 |
| novel | long | 50 | 46 | 4 | 2228 | 6619 | 1 |
| repeat_allowed | all | 170 | 148 | 22 | 24872 | 11872 | 36 |
| repeat_allowed | warm | 138 | 134 | 4 | 24595 | 10454 | 36 |
| repeat_allowed | cold | 32 | 14 | 18 | 277 | 1418 | 0 |
| repeat_allowed | short | 88 | 84 | 4 | 8774 | 3835 | 28 |
| repeat_allowed | long | 50 | 50 | 0 | 15821 | 6619 | 8 |

All five arms covered every query. All 32 cold listeners received entirely fallback rankings. None of the 14 supported cold listeners had a hit through 20. Repeated validation use, prior selection and sparse hits limit generalization. No untouched holdout, temporal subgroup inference or production performance is verified.

## Warm novel results

Hit listeners count unique eligible listeners. Native and fill count relevant items. Metrics are fractions. See metrics → arm → protocol → warm in the JSON for unrounded values.

| Arm | K | Precision | Recall | NDCG | MAP | HR | Hit listeners | Native | Fill |
|---|---|---|---|---|---|---|---|---|---|
| Frozen | 5 | 0.00366972 | 0.00094201 | 0.00275950 | 0.00097859 | 0.01834862 | 2 | 2 | 0 |
| Frozen | 10 | 0.00183486 | 0.00094201 | 0.00179072 | 0.00048930 | 0.01834862 | 2 | 2 | 0 |
| Frozen | 20 | 0.00321101 | 0.00243828 | 0.00294478 | 0.00046992 | 0.05504587 | 6 | 7 | 0 |
| Item-KNN | 5 | 0.00366972 | 0.00089055 | 0.00622312 | 0.00366972 | 0.01834862 | 2 | 2 | 0 |
| Item-KNN | 10 | 0.00550459 | 0.00267856 | 0.00684743 | 0.00239988 | 0.05504587 | 6 | 6 | 0 |
| Item-KNN | 20 | 0.00504587 | 0.00469855 | 0.00695916 | 0.00173462 | 0.09174312 | 10 | 11 | 0 |
| H02 | 5 | 0.00366972 | 0.00094201 | 0.00275950 | 0.00097859 | 0.01834862 | 2 | 2 | 0 |
| H02 | 10 | 0.00275229 | 0.00117724 | 0.00242771 | 0.00060398 | 0.02752294 | 3 | 3 | 0 |
| H02 | 20 | 0.00321101 | 0.00243828 | 0.00301715 | 0.00049717 | 0.05504587 | 6 | 7 | 0 |
| H03 | 5 | 0.00366972 | 0.00052194 | 0.00431528 | 0.00220183 | 0.01834862 | 2 | 2 | 0 |
| H03 | 10 | 0.00458716 | 0.00170537 | 0.00471108 | 0.00160041 | 0.03669725 | 4 | 5 | 0 |
| H03 | 20 | 0.00366972 | 0.00264972 | 0.00414461 | 0.00091999 | 0.06422018 | 7 | 8 | 0 |
| Combined | 5 | 0.00366972 | 0.00052194 | 0.00431528 | 0.00220183 | 0.01834862 | 2 | 2 | 0 |
| Combined | 10 | 0.00366972 | 0.00146394 | 0.00423882 | 0.00155963 | 0.02752294 | 3 | 4 | 0 |
| Combined | 20 | 0.00321101 | 0.00250175 | 0.00391282 | 0.00092543 | 0.05504587 | 6 | 7 | 0 |

### Absolute changes from each reference

Combined minus reference. H02 and H03 are descriptive only.

| Reference | K | Δ Precision | Δ Recall | Δ NDCG | Δ MAP | Δ HR | Δ hit listeners |
|---|---|---|---|---|---|---|---|
| Frozen | 5 | 0.00000000 | -0.00042007 | 0.00155578 | 0.00122324 | 0.00000000 | 0 |
| Frozen | 10 | 0.00183486 | 0.00052194 | 0.00244810 | 0.00107034 | 0.00917431 | 1 |
| Frozen | 20 | -0.00000000 | 0.00006348 | 0.00096804 | 0.00045551 | 0.00000000 | 0 |
| Item-KNN | 5 | 0.00000000 | -0.00036861 | -0.00190785 | -0.00146789 | 0.00000000 | 0 |
| Item-KNN | 10 | -0.00183486 | -0.00121462 | -0.00260861 | -0.00084025 | -0.02752294 | -3 |
| Item-KNN | 20 | -0.00183486 | -0.00219680 | -0.00304634 | -0.00080919 | -0.03669725 | -4 |
| H02 | 5 | 0.00000000 | -0.00042007 | 0.00155578 | 0.00122324 | 0.00000000 | 0 |
| H02 | 10 | 0.00091743 | 0.00028670 | 0.00181111 | 0.00095566 | 0.00000000 | 0 |
| H02 | 20 | -0.00000000 | 0.00006348 | 0.00089567 | 0.00042826 | 0.00000000 | 0 |
| H03 | 5 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 |
| H03 | 10 | -0.00091743 | -0.00024143 | -0.00047226 | -0.00004077 | -0.00917431 | -1 |
| H03 | 20 | -0.00045872 | -0.00014797 | -0.00023179 | 0.00000544 | -0.00917431 | -1 |

### Exposure across all warm queries

Catalog fractions use the eligible union and the full catalog. Tail uses the registered bottom 80%. Whole artist credits proxy diversity. Same-credit share uses known pairs.

| Arm | K | Eligible catalog | Full catalog | Tail | Known credits | Credits/list | Same-credit pairs | Fill positions |
|---|---|---|---|---|---|---|---|---|
| Frozen | 5 | 0.00045576 | 0.00045576 | 0.29275362 | 1.00000000 | 3.70289855 | 0.21376812 | 0 |
| Frozen | 10 | 0.00088085 | 0.00088085 | 0.30434783 | 1.00000000 | 6.29710145 | 0.24524960 | 0 |
| Frozen | 20 | 0.00169670 | 0.00169670 | 0.31340580 | 1.00000000 | 11.27536232 | 0.24477498 | 0 |
| Item-KNN | 5 | 0.00042801 | 0.00042801 | 0.07971014 | 1.00000000 | 4.15217391 | 0.12173913 | 45 |
| Item-KNN | 10 | 0.00082972 | 0.00082972 | 0.09347826 | 1.00000000 | 7.41304348 | 0.10789050 | 90 |
| Item-KNN | 20 | 0.00157107 | 0.00157107 | 0.08804348 | 1.00000000 | 14.19565217 | 0.06983219 | 180 |
| H02 | 5 | 0.00045211 | 0.00045211 | 0.28840580 | 1.00000000 | 3.68115942 | 0.22028986 | 0 |
| H02 | 10 | 0.00087209 | 0.00087209 | 0.29347826 | 1.00000000 | 6.31159420 | 0.24186795 | 0 |
| H02 | 20 | 0.00168793 | 0.00168793 | 0.30724638 | 1.00000000 | 11.05072464 | 0.25305111 | 0 |
| H03 | 5 | 0.00040756 | 0.00040756 | 0.15942029 | 1.00000000 | 4.12318841 | 0.11449275 | 0 |
| H03 | 10 | 0.00080854 | 0.00080854 | 0.20579710 | 1.00000000 | 7.23913043 | 0.11256039 | 0 |
| H03 | 20 | 0.00160321 | 0.00160321 | 0.22608696 | 1.00000000 | 12.89130435 | 0.11353928 | 0 |
| Combined | 5 | 0.00040245 | 0.00040245 | 0.14057971 | 1.00000000 | 4.18840580 | 0.10652174 | 0 |
| Combined | 10 | 0.00080562 | 0.00080562 | 0.19565217 | 1.00000000 | 7.28985507 | 0.11062802 | 0 |
| Combined | 20 | 0.00159371 | 0.00159371 | 0.22137681 | 1.00000000 | 12.91304348 | 0.11155606 | 0 |

## Warm repeat allowed results

Hit listeners count unique eligible listeners. Native and fill count relevant items. Metrics are fractions. See metrics → arm → protocol → warm in the JSON for unrounded values.

| Arm | K | Precision | Recall | NDCG | MAP | HR | Hit listeners | Native | Fill |
|---|---|---|---|---|---|---|---|---|---|
| Frozen | 5 | 0.05671642 | 0.00507012 | 0.05648215 | 0.04345771 | 0.13432836 | 18 | 38 | 0 |
| Frozen | 10 | 0.06119403 | 0.00887903 | 0.06042165 | 0.03923892 | 0.22388060 | 30 | 82 | 0 |
| Frozen | 20 | 0.05671642 | 0.01454505 | 0.05884086 | 0.03200742 | 0.29850746 | 40 | 152 | 0 |
| Item-KNN | 5 | 0.02537313 | 0.00063650 | 0.02646964 | 0.01333333 | 0.10447761 | 14 | 17 | 0 |
| Item-KNN | 10 | 0.04328358 | 0.00277349 | 0.03883758 | 0.01469794 | 0.20895522 | 28 | 58 | 0 |
| Item-KNN | 20 | 0.04029851 | 0.00553147 | 0.03838121 | 0.01173091 | 0.29850746 | 40 | 108 | 0 |
| H02 | 5 | 0.06417910 | 0.00491080 | 0.06074651 | 0.04549751 | 0.15671642 | 21 | 43 | 0 |
| H02 | 10 | 0.06865672 | 0.00952491 | 0.06579162 | 0.04282871 | 0.23880597 | 32 | 92 | 0 |
| H02 | 20 | 0.06343284 | 0.01537216 | 0.06441782 | 0.03752069 | 0.29850746 | 40 | 170 | 0 |
| H03 | 5 | 0.07313433 | 0.00563522 | 0.07290534 | 0.05482587 | 0.17164179 | 23 | 49 | 0 |
| H03 | 10 | 0.07164179 | 0.00909176 | 0.07270200 | 0.04602079 | 0.26865672 | 36 | 96 | 0 |
| H03 | 20 | 0.06679104 | 0.01617841 | 0.07057077 | 0.03904915 | 0.34328358 | 46 | 179 | 0 |
| Combined | 5 | 0.07761194 | 0.00580170 | 0.07940842 | 0.05820896 | 0.19402985 | 26 | 52 | 0 |
| Combined | 10 | 0.07238806 | 0.00886102 | 0.07633688 | 0.04935827 | 0.26865672 | 36 | 97 | 0 |
| Combined | 20 | 0.06828358 | 0.01581356 | 0.07383335 | 0.04055931 | 0.35820896 | 48 | 183 | 0 |

### Absolute changes from each reference

Combined minus reference. H02 and H03 are descriptive only.

| Reference | K | Δ Precision | Δ Recall | Δ NDCG | Δ MAP | Δ HR | Δ hit listeners |
|---|---|---|---|---|---|---|---|
| Frozen | 5 | 0.02089552 | 0.00073158 | 0.02292626 | 0.01475124 | 0.05970149 | 8 |
| Frozen | 10 | 0.01119403 | -0.00001800 | 0.01591523 | 0.01011934 | 0.04477612 | 6 |
| Frozen | 20 | 0.01156716 | 0.00126851 | 0.01499249 | 0.00855189 | 0.05970149 | 8 |
| Item-KNN | 5 | 0.05223881 | 0.00516520 | 0.05293878 | 0.04487562 | 0.08955224 | 12 |
| Item-KNN | 10 | 0.02910448 | 0.00608754 | 0.03749930 | 0.03466033 | 0.05970149 | 8 |
| Item-KNN | 20 | 0.02798507 | 0.01028209 | 0.03545214 | 0.02882840 | 0.05970149 | 8 |
| H02 | 5 | 0.01343284 | 0.00089090 | 0.01866191 | 0.01271144 | 0.03731343 | 5 |
| H02 | 10 | 0.00373134 | -0.00066389 | 0.01054527 | 0.00652955 | 0.02985075 | 4 |
| H02 | 20 | 0.00485075 | 0.00044139 | 0.00941553 | 0.00303862 | 0.05970149 | 8 |
| H03 | 5 | 0.00447761 | 0.00016648 | 0.00650308 | 0.00338308 | 0.02238806 | 3 |
| H03 | 10 | 0.00074627 | -0.00023074 | 0.00363488 | 0.00333748 | 0.00000000 | 0 |
| H03 | 20 | 0.00149254 | -0.00036486 | 0.00326258 | 0.00151017 | 0.01492537 | 2 |

### Exposure across all warm queries

Catalog fractions use the eligible union and the full catalog. Tail uses the registered bottom 80%. Whole artist credits proxy diversity. Same-credit share uses known pairs.

| Arm | K | Eligible catalog | Full catalog | Tail | Known credits | Credits/list | Same-credit pairs | Fill positions |
|---|---|---|---|---|---|---|---|---|
| Frozen | 5 | 0.00044189 | 0.00044189 | 0.26231884 | 1.00000000 | 3.16666667 | 0.34637681 | 0 |
| Frozen | 10 | 0.00086990 | 0.00086990 | 0.27898551 | 1.00000000 | 5.30434783 | 0.35684380 | 0 |
| Frozen | 20 | 0.00171204 | 0.00171204 | 0.30833333 | 1.00000000 | 9.26086957 | 0.34176201 | 0 |
| Item-KNN | 5 | 0.00038638 | 0.00038638 | 0.10289855 | 1.00000000 | 3.91304348 | 0.18985507 | 45 |
| Item-KNN | 10 | 0.00075230 | 0.00075230 | 0.09057971 | 1.00000000 | 6.80434783 | 0.17359098 | 90 |
| Item-KNN | 20 | 0.00145713 | 0.00145713 | 0.09275362 | 1.00000000 | 12.37681159 | 0.14938978 | 180 |
| H02 | 5 | 0.00044262 | 0.00044262 | 0.23043478 | 1.00000000 | 3.08695652 | 0.37246377 | 0 |
| H02 | 10 | 0.00087501 | 0.00087501 | 0.25072464 | 1.00000000 | 5.12318841 | 0.37954911 | 0 |
| H02 | 20 | 0.00171350 | 0.00171350 | 0.28876812 | 1.00000000 | 8.92028986 | 0.35892449 | 0 |
| H03 | 5 | 0.00043677 | 0.00043677 | 0.12173913 | 1.00000000 | 3.25362319 | 0.33260870 | 0 |
| H03 | 10 | 0.00083192 | 0.00083192 | 0.14347826 | 1.00000000 | 5.89855072 | 0.27504026 | 0 |
| H03 | 20 | 0.00161928 | 0.00161928 | 0.17934783 | 1.00000000 | 10.93478261 | 0.22070938 | 0 |
| Combined | 5 | 0.00043970 | 0.00043970 | 0.11594203 | 1.00000000 | 3.15217391 | 0.35362319 | 0 |
| Combined | 10 | 0.00083922 | 0.00083922 | 0.13623188 | 1.00000000 | 5.81159420 | 0.28663446 | 0 |
| Combined | 20 | 0.00161782 | 0.00161782 | 0.16847826 | 1.00000000 | 10.87681159 | 0.21994661 | 0 |

## Retrieval and ranking diagnosis

Across all listeners, expansion raised novel union reach from 165 to 271 of 3,838 eligible pairs. Still, 3,567 were absent. At 512, RRF retained all 271 as positive scores versus 268 for H02. Combined and H02 each reached three listeners at ten. H03 reached four with narrower heads and higher novel NDCG than Combined. Greater retrieval did not translate into additive discovery gains. Against Item-KNN, three relevant items entered the novel top ten and five exited. Standalone KNN ranks directly across eligible items. Its head diagnostics describe the truncated source, not a ceiling on standalone retrieval.

Warm novel @10 tail exposure fell from 30.43% for Frozen to 19.57% for Combined. Eligible catalog coverage fell from 0.0881% to 0.0806%. Credits per list improved against Frozen but fell below Item-KNN. Warm repeat @10 tail share fell from 27.90% to 13.62% against Frozen and recall slipped despite higher NDCG. The aggregate owner_tradeoff_review list retains all 109 unfavorable cells across primary references, groups, protocols and cutoffs, with overlapping cohorts. See metrics for every group including short, long, cold and all.

### Source attribution across all queries

Each source cell shows exclusive / shared positive pairs. Shared columns overlap between sources. Distinct union equals exclusive plus shared.

| Head | Protocol | Eligible | Absent | Exclusive | Shared | Union | Popularity | Content | KNN | ALS |
|---|---|---|---|---|---|---|---|---|---|---|
| 256 | repeat_allowed | 24872 | 21545 | 2607 | 720 | 3327 | 43 / 43 | 618 / 421 | 609 / 358 | 1337 / 649 |
| 256 | novel | 3838 | 3673 | 146 | 19 | 165 | 11 / 11 | 55 / 6 | 51 / 10 | 29 / 13 |
| 512 | repeat_allowed | 24872 | 19576 | 3753 | 1543 | 5296 | 64 / 83 | 767 / 947 | 727 / 758 | 2195 / 1427 |
| 512 | novel | 3838 | 3567 | 228 | 43 | 271 | 16 / 22 | 101 / 14 | 76 / 25 | 35 / 28 |

| Arm | Protocol | Eligible | Raw union positives | Positive fusion | Native hits 5/10/20 | Fill hits 5/10/20 |
|---|---|---|---|---|---|---|
| Frozen | repeat_allowed | 24872 | 3327 | 3308 | 38 / 82 / 152 | 0 / 0 / 0 |
| Frozen | novel | 3838 | 165 | 163 | 2 / 2 / 7 | 0 / 0 / 0 |
| Item-KNN | repeat_allowed | 24872 | 967 | 967 | 17 / 58 / 108 | 0 / 0 / 0 |
| Item-KNN | novel | 3838 | 61 | 61 | 2 / 6 / 11 | 0 / 0 / 0 |
| H02 | repeat_allowed | 24872 | 5296 | 5277 | 43 / 92 / 170 | 0 / 0 / 0 |
| H02 | novel | 3838 | 271 | 268 | 2 / 3 / 7 | 0 / 0 / 0 |
| H03 | repeat_allowed | 24872 | 3327 | 3327 | 49 / 96 / 179 | 0 / 0 / 0 |
| H03 | novel | 3838 | 165 | 165 | 2 / 5 / 8 | 0 / 0 / 0 |
| Combined | repeat_allowed | 24872 | 5296 | 5296 | 52 / 97 / 183 | 0 / 0 / 0 |
| Combined | novel | 3838 | 271 | 271 | 2 / 4 / 7 | 0 / 0 / 0 |

### Relevant pair movement across all queries

Combined relative to each reference. Direction and unchanged counts cover retained pairs only.

| Reference | Protocol | K | Entered | Exited | Up | Down | Same |
|---|---|---|---|---|---|---|---|
| Frozen | repeat_allowed | 5 | 26 | 12 | 6 | 8 | 12 |
| Frozen | repeat_allowed | 10 | 38 | 23 | 26 | 16 | 17 |
| Frozen | repeat_allowed | 20 | 55 | 24 | 58 | 45 | 25 |
| Frozen | novel | 5 | 1 | 1 | 1 | 0 | 0 |
| Frozen | novel | 10 | 2 | 0 | 1 | 1 | 0 |
| Frozen | novel | 20 | 2 | 2 | 3 | 2 | 0 |
| Item-KNN | repeat_allowed | 5 | 49 | 14 | 0 | 2 | 1 |
| Item-KNN | repeat_allowed | 10 | 85 | 46 | 6 | 3 | 3 |
| Item-KNN | repeat_allowed | 20 | 147 | 72 | 14 | 17 | 5 |
| Item-KNN | novel | 5 | 2 | 2 | 0 | 0 | 0 |
| Item-KNN | novel | 10 | 3 | 5 | 0 | 1 | 0 |
| Item-KNN | novel | 20 | 5 | 9 | 0 | 2 | 0 |
| H02 | repeat_allowed | 5 | 20 | 11 | 10 | 12 | 10 |
| H02 | repeat_allowed | 10 | 34 | 29 | 27 | 21 | 15 |
| H02 | repeat_allowed | 20 | 54 | 41 | 55 | 55 | 19 |
| H02 | novel | 5 | 1 | 1 | 1 | 0 | 0 |
| H02 | novel | 10 | 1 | 0 | 2 | 1 | 0 |
| H02 | novel | 20 | 2 | 2 | 3 | 2 | 0 |
| H03 | repeat_allowed | 5 | 7 | 4 | 1 | 1 | 43 |
| H03 | repeat_allowed | 10 | 11 | 10 | 6 | 10 | 70 |
| H03 | repeat_allowed | 20 | 8 | 4 | 19 | 38 | 118 |
| H03 | novel | 5 | 0 | 0 | 0 | 0 | 2 |
| H03 | novel | 10 | 0 | 1 | 1 | 0 | 3 |
| H03 | novel | 20 | 0 | 1 | 1 | 2 | 4 |

## Execution and evidence

[Corrected execution manifest](../../configs/novel_discovery_d02_e01_execution.json) SHA-256 `e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09`

Private evidence SHA-256 `f0c0bbace68c6c04e1648bf0ef4e5ca2f82b19e95c2adb40833eb1f7a7ae1c26` recorded separately by the supervisor in the run record before recomputation.

Public projection SHA-256 `ae2c85add05d05b5e1c782853d68eb0e8da51aa7705ec92c9002fc1383757d8d`

Windows invoked `experiments/discovery_e01/launch.ps1 -ManifestSha e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09 -Live` once. Wrapper window 21:31:35–21:33:43 UTC+7. The [supervisor](../../experiments/discovery_e01/runner.py) exited 0. WSL Ubuntu Python 3.12.9, one scoring worker, one thread per numerical and Arrow pool. Verified 176 public pins, interpreter, seccomp library and 128 locked versions. The worker verified all 27 private files with descriptor and identity checks, retained only needed buffers and blocked native file opens during decoding. The active worker showed seccomp filter mode 2. REV-02 prospective protection relies on these enforced checks and successful completion. No per-input audit transcript was emitted.

[Comparison](../../experiments/discovery_e01/comparison.py) completion required exact identity, history and relevance pairing, registered support vectors, nested 256 prefixes, archived heads, unions and four ordered reference hashes before fresh 512 retrieval. H02 and Combined 512 heads, unions and attribution matched before ranking. Historical H02 512 equality remains unverified. Frozen and H02 use min-max at 256 and 512 respectively. H03 and Combined use weighted RRF60 at 256 and 512 with unchanged adaptive weights, masks and independent fill.

The [local verifier](../../experiments/discovery_e01/verify.py) accepted the trusted digest, owner-only directory 0700 and file 0600, private paired records, ordering and protocol digests. It checked the archived references and reconstructed both contrasts and the final decision exactly in a separate process without scoring. Only the [public projection](../../experiments/discovery_e01/public.py) was exported. It excludes listener records and proof objects. This confirms inference from retained scores. The candidate ranking lacks an external archive anchor. Excluded cold positives were checked by the coordinator, outside the three support fields independently reconstructed.

| Resource | Observed | Limit |
|---|---|---|
| Supervised comparison | 120.422178669 s | 900 s |
| Peak process tree | 1,154,662,400 bytes | min(2 GiB, half launch available) |
| Peak private scratch | 315,392 bytes | 1 GiB |
| WSL and hosting C drive | Preflight 1,018,451,456,000 and 34,130,341,888 bytes respectively | ≥8 GiB each |
| New swap-out | Zero at enforced checks | Zero |

The supervisor enforced resource limits throughout polling. Preflight available memory was 7,168,696 KiB. Exact internal launch availability and minimum free-space readings were not exported. Windows volume identification preceded mounted-volume sampling. Retain [PRE-03/04](novel_discovery_d02_preflight_review.md) and [L1–L4](novel_discovery_d02_e01_review.md). No retry, test or holdout access, fitting, serving or deployment change.

### Post-review reconciliation

[Builder verification receipt](novel_discovery_d02_verification_receipt.json) binds the original run record to the successful local verifier exit and projected bytes. REV-02 prospective retention passed for D02. The pinned verifier checked shared pairing digests across five arms for each protocol, complete ordered-item and native-boundary fingerprints for all ten arm/protocol combinations and retained row bindings. Exact listener, history and binary relevance keys were checked in memory. Historical H04 evidence remains unchanged. Aggregate checks reconciled 150 metric cells against native plus fill totals, all 24 movement rows against before/after totals, cohort support across arms and all four source-union splits.
