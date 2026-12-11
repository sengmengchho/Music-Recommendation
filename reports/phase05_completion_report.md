# Phase 05 completion report

**Status** — All eight Phase 05 tasks are verified. Owner approval is pending.

## Standalone validation comparison

All trials used frozen training artifacts for fit and the same **170 validation queries** for selection. Each ranking used the full eligible **1,369,130-item training catalog**, ascending item index for tied scores, and the selected popularity ranking for cold-start and fill. Test scoring remains frozen.

| Protocol | Total queries | Eligible | Unsupported | Warm eligible | Cold eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeat-allowed | 170 | 148 | 22 | 134 | 14 |
| Novel discovery | 170 | 123 | 47 | 109 | 14 |

Novel discovery removes the listener's frozen training-history items from candidates and relevance. Cold listener queries have empty history. Cold items remain counted in holdout evidence without a training-catalog index. Ranking uses binary unique-recording relevance. Macro metrics include eligible queries, with unsupported counts shown separately. Precision divides by K, recall by unique eligible positives, MAP by the smaller of K or eligible positives, and NDCG by the ideal binary ranking. Coverage divides distinct recommended items by the training catalog size across all queries.

| Model | Repeat P@10 | Repeat R@10 | Repeat NDCG@10 | Repeat MAP@10 | Repeat HR@10 | Novel NDCG@10 | Repeat catalog coverage@10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.006757 | 0.000514 | 0.007874 | 0.002620 | 0.067568 | 0.003959 | 0.0007% |
| Content-based | 0.032432 | 0.006363 | 0.034337 | 0.017028 | 0.135135 | 0.000637 | 0.0877% |
| Item-KNN | 0.039189 | 0.002511 | 0.035164 | 0.013308 | 0.189189 | 0.006068 | 0.0752% |
| Implicit ALS | 0.052027 | 0.006156 | 0.049157 | 0.033531 | 0.128378 | 0.001459 | 0.0752% |

**Implicit ALS** ranked highest on repeat-allowed NDCG@10 (**0.049157**). **Item-KNN** ranked highest on novel NDCG@10 (**0.006068**). These are validation results. [Full K=5/10/20 comparison with cohort metrics and every trial](phase05_model_comparison.json)

## Verified deliverables

| Task | Evidence |
| --- | --- |
| P05.1 | `src/models/contracts.py` centralizes deterministic ranking, candidate filters and fallback. Unknown index −1 is excluded from array indexing. |
| P05.2 | `src/evaluation/metrics.py` and `benchmark.py` provide hand-tested metrics and a validation-only benchmark. |
| P05.3 | Distinct training listeners won over raw play count and supplies the shared popularity order. [Notebook 04](../notebooks/04_popularity.ipynb) |
| P05.4 | Log-play profiles won over binary profiles. Sparse cosine supports training listeners and seed recordings, with popularity fallback for unknown or empty inputs. [Notebook 05](../notebooks/05_content_based.ipynb) |
| P05.5 | Exact binary co-listening cosine within the support-filtered graph selected **20 neighbors**. Eligible items had at least **3** training listeners and edges at least **2** shared listeners. **49,876** items qualified. Blocks held at most **128 rows** and **1,660,091** sparse entries. [Notebook 06](../notebooks/06_item_knn.ipynb) |
| P05.6 | CPU implicit **0.7.3** selected **32 factors**, regularization **0.05**, **8 iterations**, and scale **40.0**. Random seed **42**. The observed confidence formula is **1 + scale × log1p(train count)** with estimator alpha **1.0**. [Notebook 07](../notebooks/07_als.ipynb) |
| P05.7 | `scripts/train_models.py compare` verified all hashes, reloaded four selected artifacts and reproduced identical validation rankings, metrics and denominators. |
| P05.8 | This report, complete regression and the private model bundle manifest freeze the selected standalone configurations for review. |

## Runtime, memory and verification

| Model | Fit + selection sec | Peak RSS MiB | Private files MiB | Reloaded p95 ms | Repeat queries with fallback |
| --- | --- | --- | --- | --- | --- |
| Popularity | 29.54 | 310.66 | 15.67 | 235.04 | 0 |
| Content-based | 37.87 | 521.84 | 22.05 | 61.67 | 32 |
| Item-KNN | 25.99 | 304.23 | 3.06 | 14.48 | 41 |
| Implicit ALS | 136.71 | 694.81 | 167.15 | 40.66 | 32 |

Latency is per listener for scoring and ranking both protocols on this WSL host. Fit and selection times include all trials. Peak RSS is a process high-water mark. Reload and comparison finished in **57.92s** with peak RSS **518,844 KiB**.

- Full WSL CPython 3.12.9 regression collected **141 tests**. **141 passed, 0 failed, 0 skipped** in **44.94 seconds**, exit 0.
- Per-task targeted tests, dataset risk carryover, and exact model build measurements are recorded in [Tracking.md](../Tracking.md) and [UPDATE.md](../UPDATE.md). The four aggregate notebooks executed in WSL in **44.16 seconds** and retain no outputs.

The private bundle at `~/.local/share/music_recommendation/phase03/models-v1/` has a manifest for each model and an index pinning all selected manifests and their Phase 04 dependencies. The JSON comparison contains artifact hashes, selected configurations, trial runtimes and memory, plus aggregate metrics. Reproduction uses [the bounded trial configuration](../configs/standalone.yaml) and `scripts/train_models.py` in the existing environment. Row-level artifacts and models stay private.

## Risks and decision

- **R-005 / R-006.** Validation has only 170 listeners. Its primary eligible mean covers 148 queries, including 14 cold listeners. The frozen test population is burst-heavy and predominantly cold. Later evaluation must preserve separate coverage and fallback reporting.
- **Candidate representation.** The support filter limits Item-KNN's native catalog. All training items remain eligible through shared popularity fill. Content coverage depends mostly on titles and artists. The ALS search used a bounded CPU grid covering factor counts 16/32, regularization 0.05/0.10, iterations 5/8 and confidence scales 20/40.
- **R-003 / R-007.** Provenance, consent and redistribution terms remain open release constraints.

**Owner decision requested** — Approve Phase 05. Phase 06 remains locked pending separate authorization.
