# P06A.4 Hybrid quality closure

15 December 2026 · Asia/Phnom_Penh · Submitted for owner review

The owner accepted H04 execution and its PASS WITH WARNINGS review. H04 failed quality and stops before serving. H02 and H03 retain experimental eligibility. Frozen Hybrid adaptive_10000_minmax with 256 candidates per source remains the deployment reference. Independent holdout performance is unverified.

## Development decisions

All comparisons used the same frozen control. Warm repeat had 134 eligible listeners and 24,595 positive pairs. Warm novel had 109 and 3,561. H01 confirmed archived parity and diagnosed retrieval. Only 165 warm novel positives reached the 256-head union, 163 had positive fused scores and two reached the top ten. [H01 diagnosis](hybrid_retrieval_diagnostics.md) · [Source ablations](hybrid_source_ablation.md) · [Review](hybrid_h01_review.md)

| Arm | Repeat NDCG@10 | Novel NDCG@10 | Registered primary Δ and paired 95% CI | Quality | Serving |
|---|---:|---:|---|---|---|
| Frozen | 0.060422 | 0.001791 | Reference | Frozen | Reference |
| H02 min-max 512 | 0.065792 | 0.002428 | Repeat +0.005370 [0.001054, 0.010448] | Pass | 12/12 |
| H03 RRF60 256 | 0.072702 | 0.004711 | Repeat +0.012280 [0.001589, 0.024322] | Pass | 12/12 |
| H04 novel weights 256 | 0.060422 | 0.001993 | Novel +0.000202 [−0.000871, 0.001479] | Fail | Ineligible |

Both repeat gains cleared the point hurdle, yet their lower confidence endpoints were below the required point gain of about 0.003021. Both passed both non-inferiority checks. The H02 novel interval touches zero and H03's crosses zero. H04 gained 11.31% from a small base but missed the absolute 0.000500 minimum, positive interval lower limit and Holm test. Novel one-sided lower bound −0.000581 missed −0.000090. Repeat parity passed. At K=5 and 20 novel native hits fell from two to one and seven to five. The short-history point estimate fell at K=10. History bands and 14 eligible cold listeners per protocol remain descriptive. [H02](hybrid_h02_head_expansion.md) · [H03](hybrid_h03_rank_fusion.md) · [H04](hybrid_h04_novel_weighting.md)

### Warm NDCG@10 non-inferiority

Each one-sided 95% lower bound must reach the negative of the smaller of 5% of the frozen mean and 0.002 repeat or 0.001 novel. The one-sided bound uses the fifth percentile. The two-sided interval uses the 2.5th and 97.5th percentiles. H03 therefore passes novel non-inferiority even though its two-sided interval crosses zero. Repeat parity is a control for H04.

| Arm | Protocol | Signed floor | One-sided lower | Decision |
|---|---|---:|---:|---|
| H02 | novel | -0.0000895362 | 0.0000000000 | Pass |
| H02 | repeat_allowed | -0.0020000000 | 0.0016610733 | Pass |
| H03 | novel | -0.0000895362 | 0.0000637991 | Pass |
| H03 | repeat_allowed | -0.0020000000 | 0.0030343453 | Pass |
| H04 | novel | -0.0000895362 | -0.0005806902 | Fail |
| H04 | repeat_allowed | -0.0020000000 | 0.0000000000 | Pass |

All effects, margins and Holm adjustments use unrounded saved values. Displayed values are rounded. The paired percentile intervals use 10,000 history-stratified listener bootstrap replicates with seed 42.

### Final Holm family, closed

| Primary | Raw p | Final adjusted p | Reject at 0.05 |
|---|---:|---:|---|
| H02 repeat | 0.00843992 | 0.02531975 | Yes |
| H03 repeat | 0.01679983 | 0.03359966 | Yes |
| H04 novel | 0.49878501 | 0.49878501 | No |

The ordered raw values use multipliers 3, 2, 1 with cumulative maxima capped at one. Each comparison was against Frozen. Earlier provisional records and decisions stand. These outcomes establish no H03-versus-H02 superiority. [Final aggregate](hybrid_h04_results.json)

## Coverage and diversity costs

Warm cohort changes from Frozen at K=5 / 10 / 20. Catalog, tail and same-credit share use percentage points. Credits are distinct known whole artist credits per list. Positive same-credit changes indicate more repetition. Tail means the bottom 80% by training plays with index ties.

| Arm and mode | Catalog Δ pp | Tail Δ pp | Credits/list Δ | Same-credit pairs Δ pp |
|---|---|---|---|---|
| H02 repeat | +0.00007 / +0.00051 / +0.00015 | -3.188 / -2.826 / -1.957 | -0.080 / -0.181 / -0.341 | +2.609 / +2.271 / +1.716 |
| H02 novel | -0.00037 / -0.00088 / -0.00088 | -0.435 / -1.087 / -0.616 | -0.022 / +0.014 / -0.225 | +0.652 / -0.338 / +0.828 |
| H03 repeat | -0.00051 / -0.00380 / -0.00928 | -14.058 / -13.551 / -12.899 | +0.087 / +0.594 / +1.674 | -1.377 / -8.180 / -12.105 |
| H03 novel | -0.00482 / -0.00723 / -0.00935 | -13.333 / -9.855 / -8.732 | +0.420 / +0.942 / +1.616 | -9.928 / -13.269 / -13.124 |
| H04 repeat | +0.00000 / +0.00000 / +0.00000 | +0.000 / +0.000 / +0.000 | +0.000 / +0.000 / +0.000 | +0.000 / +0.000 / +0.000 |
| H04 novel | +0.00226 / +0.00526 / +0.01088 | +14.638 / +11.377 / +8.949 | -0.797 / -1.152 / -1.710 | +22.899 / +14.557 / +10.828 |

H02 reduced novel catalog coverage and tail exposure despite widening retrieval. H03 concentrated both protocols on a smaller catalog and exposed less of the tail while increasing artist-credit variety. H04 reached more of the tail but concentrated artist credits. Cold listeners received common popularity fill with zero measured hits. Unknown recordings remained unavailable. The saved JSON files retain every cohort, including unsupported queries. [H02](hybrid_h02_results.json) · [H03](hybrid_h03_results.json) · [H04](hybrid_h04_results.json)

## Serving and residual issues

The 12 checks require ≤10% increase in each of six uncached p95 comparisons (median of five restart p95 values for each protocol at concurrency 1, 2 and 4) and in maximum process-tree RSS for each of five steady scenarios and first-cold startup. Each benchmark completed 50,000 steady and 60 fresh-process observations. Worst registered uncached p95 and RSS increases were respectively 2.01% and 0.04% for H02, 1.90% and 0.98% for H03. The registered median restart rule stands. H03 warm sequential novel restart p95 was 255.27 ms and 253.56 ms in restarts 1 and 2. Investigate both under separately authorized P06A.7. Single-host results do not establish production capacity. [H02 benchmark](hybrid_h02_serving_benchmark.md) · [H03 benchmark](hybrid_h03_serving_benchmark.md)

Retain all original review dispositions. H04 checked exact repeat IDs, order and fallback boundary in memory. The independent reviewer had aggregate evidence only. A separate repeat-order digest was never retained. Project-root, SHA-256 and JSON-loading helpers were outside the H04 execution manifest. Keep that scope warning open for owner disposition before any future run. Retain checkpoint-based memory enforcement and the local review attestation limitations. [H02 review](hybrid_h02_review.md) · [H02 serving review](hybrid_h02_serving_benchmark_review.md) · [H03 review](hybrid_h03_review.md) · [H03 serving review](hybrid_h03_serving_benchmark_review.md) · [H04 review](hybrid_h04_review.md)

## Boundary verification

WSL Ubuntu Python 3.12.9, OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS each set to 1. The full command `.venv/bin/python -B -m pytest -q -p no:cacheprovider` exited 0 with **249 passed, zero failed, zero skipped in 44.15 s**. No quality or serving experiment was repeated.

The environment and deployment verification functions in [verify_phase06.py](../../scripts/verify_phase06.py) matched 128 dependency pins, the private deployment manifest and 17 referenced dependencies. With the historical-test guard active, the builder checked 49 distinct paths across the public and execution pin maps, including the [evaluation lock](../phase06_evaluation_lock.json), then compared the six saved aggregates to their owner-only WSL copies (0700 directories, 0600 files). An initial path lookup used the deployment parent. Resolving the sibling phase06a directory fixed the check. Registration fingerprints, available execution-manifest hashes and both benchmark fixture and preflight-summary fingerprints matched. This scope excludes private per-request timing reconstruction and historical test files.

| Aggregate | SHA-256 |
|---|---|
| [hybrid_retrieval_diagnostics](hybrid_retrieval_diagnostics.json) | `daac4f9810dd65c8b42f2accce633dbdc523a1ae329c1af67f2ac7d8555ca29d` |
| [hybrid_h02_results](hybrid_h02_results.json) | `1dba23811ea9cdf433d8d86df42173c94cc473dc342364442714362946b46e75` |
| [hybrid_h02_serving_benchmark_results](hybrid_h02_serving_benchmark_results.json) | `157471e36b5e963d28ad355f702c26181271667cc6a6508dcd8c37a8e38c2959` |
| [hybrid_h03_results](hybrid_h03_results.json) | `150a9164f51d398c059691c94a1911890b4f1e9dd10bf8338802d677de40c24a` |
| [hybrid_h03_serving_benchmark_results](hybrid_h03_serving_benchmark_results.json) | `82c0577cf9ec39a312ca4b67145791d7f90081669172149d1e1c4070a6648207` |
| [hybrid_h04_results](hybrid_h04_results.json) | `19a4bbf494376e55d685e85e255a1434e10652ecfe768921b9ea1431ecb6cc39` |

All artifacts and earlier findings stay archived. Rollback consists of continuing to use the frozen reference. [Next discovery plan](novel_discovery_improvement_plan.md) requires separate authorization.

## Independent closure review

OpenCode reviewer, hy4-flash-free, session `ses_d8653cacdffemv0zTsbbDK50Ad`, returned **PASS WITH WARNINGS** on the two aggregate drafts. It confirmed the final family arithmetic and prospective separation, with no confirmed P0/P1. Tests, underlying files, fingerprints and private artifacts were outside its independent review.

* REV-01 (P2) addressed by the builder after review. Recomputed all six NI decisions and Holm adjustments from saved aggregates. The fifth percentile is positive for H03 novel. Its separate 2.5th percentile is negative. The decision stands.
* REV-02 (P2) remains for owner disposition before D01. Retain H04 as a negative result, acknowledge the missing independent repeat-order evidence and incomplete helper fingerprint scope, and require complete helper pins and separate private protocol order and fallback digests in any new approved run. Reconstructing missing H04 evidence would require an unauthorized replay.
* REV-03 through REV-05 (P3) clarified in the reports after review. The additional two-sided confidence hurdle, percentile method, rounding convention and 12 serving checks are now explicit. The P06A.7 variability investigation remains pending.
