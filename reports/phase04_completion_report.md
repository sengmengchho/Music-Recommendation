# Phase 04 completion report

**Status** — All eight Phase 04 tasks are verified and ready for owner approval.

## Feature inputs and outputs

The owner-approved Phase 03 split is pinned by its cutoff-manifest SHA-256 and train-file hash. Feature fitting used the **6,549,970 training events** before validation starts on 2026-11-03 UTC. The test window still starts on 2026-11-17 UTC, with scoring frozen. The Phase 03 direct recording keys and holdout aliases were carried forward unchanged.

| Task | Verified deliverable |
| --- | --- |
| P04.1 | Private indexed and invertible user and item mappings contain **188 listeners** and **1,369,130 recording keys**. Unseen IDs return index −1. |
| P04.2 | Integer play-count CSR is **188 × 1,369,130** with **1,630,714** observed pairs and **6,549,970** total listens. Sparsity is **99.3665%**. |
| P04.3 | Log weights and observed ALS confidence preserve the same sparsity pattern. Default observed confidence is **1 + 40 × log1p(count)**, ranging from **28.7259 to 337.8889**. The installed implicit 0.7.3 fixed-factor test confirms that the saved confidence uses estimator alpha **1.0**. |
| P04.4 | The catalog uses the latest usable training observation per item field, with source-row and timestamp provenance. All items have title and artist. **1,267,180** have album, **670** have tags, and **0** have genre in train. |
| P04.5 | The sparse item matrix is **1,369,130 × 50,000**, with **20,651,920** nonzeros. Every item has a nonempty vector. Training-only IDF weights field-specific hashed n-grams and categorical values. Hashing caps memory and can cause feature collisions. |
| P04.6 | Fixed query-history, candidate and relevance inputs retain warm and cold listeners and items. Repeat-allowed uses the training catalog and novel discovery removes training-history pairs. |
| P04.7 | Reloaded hashes, schemas, CSR structure and cohort totals all matched. Reapplied the encoder to **224** sampled catalog rows and reproduced their vectors. The aggregate notebook executed in WSL. |
| P04.8 | Frozen feature manifest, full regression, and this Phase 04 handoff. |

## Evaluation support

The two holdouts use the same frozen training history. Unique eligible listener–item pairs for warm listeners are reported below. Relevance files retain cold cases and listeners with zero catalog support. Counts for the two date slices can overlap at the listener and pair levels.

| Scope | Warm / cold listeners | Warm / cold items | Repeat-allowed pairs | Novel pairs |
| --- | --- | --- | --- | --- |
| Validation | 138 / 32 | 24,199 / 11,820 | 24,595 | 3,561 |
| Test | 176 / 28,268 | 114,359 / 749,005 | 22,161 | 3,713 |
| Test on November 29 | 155 / 27,745 | 96,044 / 712,330 | 2,487 | 651 |
| Test outside November 29 | 152 / 7,001 | 29,574 / 46,270 | 20,379 | 3,121 |

The test contract includes **28,268 empty-history queries** and **12,563 queries with no repeat-allowed catalog positive**. The JSON evidence records seen-pair repeats, event counts and four-way warm/cold cohorts for every slice.

## Runtime, storage and regression

| Stage | Elapsed seconds | Peak RSS MiB | File MiB |
| --- | --- | --- | --- |
| catalog | 30.94 | 1223.02 | 122.03 |
| content | 71.71 | 720.19 | 118.51 |
| evaluation | 7.94 | 1039.39 | 22.60 |
| interactions | 14.72 | 542.80 | 3.86 |
| mappings | 5.56 | 552.81 | 28.46 |
| weights | 3.54 | 176.03 | 7.81 |

The six feature stages occupy **318,002,079 bytes** in owner-only WSL storage. Excluding publication metadata, the largest measured build peak was **1,252,372 KiB RSS**. Artifact verification exited 0 in **8.47 seconds**, with **1,131,132 KiB peak RSS**. The existing WSL CPython 3.12.9 environment was used throughout.

- Targeted fixtures were run before each feature stage. The latest verification run passed 2 tests in 14.56 seconds. The aggregate notebook executed in 8.82 seconds and stores no outputs.
- Full boundary regression on 2026-12-10 collected **131 tests**. **131 passed, 0 failed, 0 skipped** in **39.64 seconds**, exit 0.

[Feature statistics](phase04_feature_statistics.json) · [Feature engineering notebook](../notebooks/03_feature_engineering.ipynb) · [Task ledger](../Tracking.md) · [Update history](../UPDATE.md)

The private bundle is configured relative to the WSL home under `.local/share/music_recommendation/phase03/features-v1/`. Its `manifest.json` pins the frozen Phase 03 input, training and evaluation configuration, stage manifests and file hashes. Each `scripts/build_features.py P04.n` stage uses the preceding frozen artifacts. Row-level mappings, matrices, catalog and evaluation inputs remain private.

## Risks and approval gate

- **R-005 / R-006.** November 29 holds 92.76% of test events. Test listeners are 99.38% cold, and validation covers only 170 listeners. Preserve burst and outside-burst reporting, separate warm and cold evaluation, and explicit fallback denominators.
- **Content coverage.** Genre is absent from training and tags occur on 670 items. Text and categorical encodings depend mainly on title and artist. Hash collisions limit interpretation of individual feature buckets.
- **R-003 / R-007.** Source provenance, consent and redistribution terms remain unresolved for release. Row-level artifacts are restricted to private local storage.

**Owner decision requested** — Approve Phase 04. Phase 05 remains locked pending separate authorization.
