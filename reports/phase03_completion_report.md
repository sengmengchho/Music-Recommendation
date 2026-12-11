# Phase 03 completion report

**Status** — All seven Phase 03 tasks are verified. This report is ready for owner approval.

## Frozen chronological policy

The owner approved two 14-calendar-day holdouts on 2026-12-10. Validation starts at **2026-11-03T00:00:00Z** and test starts at **2026-11-17T00:00:00Z**. Both starts are inclusive. Each timestamp belongs to one split. These cutoffs follow the [cleaned-data comparison](phase03_split_comparison.md). The calendar candidate provided 107,558 non-burst test events and 145 warm listeners with catalog positives outside the burst. The row-based alternative had six events and zero such listeners. The decision used temporal coverage and evaluation support before model fitting. Test scoring remains frozen in `configs/evaluation.yaml`.

| Split | Rows | Share | First event (UTC) | Last event (UTC) |
| --- | --- | --- | --- | --- |
| Train | 6,549,970 | 80.91% | 2022-01-01T00:01:23+00:00 | 2026-11-02T23:59:40+00:00 |
| Validation | 60,025 | 0.74% | 2026-11-03T00:00:25+00:00 | 2026-11-16T23:59:31+00:00 |
| Test | 1,485,080 | 18.35% | 2026-11-17T00:00:31+00:00 | 2026-11-30T00:55:23+00:00 |

All **8,095,075** events reconciled with **zero exclusions**. The test split includes all **1,377,522 eligible November 29 events**. Genuine repeats and metadata-only duplicate candidates were retained.

## Recording identity and evaluation support

Training keys are direct observations using a valid MBID with namespaced MSID fallback. The saved training split reproduced **25,139** eligible aliases and **233** ambiguous MSIDs. For holdout rows without a direct MBID, only an unambiguous training alias can change the effective key. The validator checked both keys on every stored row. The training catalog has **1,369,130** items and **188** listeners.

| Scope | Rows | Warm listeners | Cold listeners | Warm items | Cold items | Training-catalog rows |
| --- | --- | --- | --- | --- | --- | --- |
| Validation | 60,025 | 138 | 32 | 24,199 | 11,820 | 42,246 |
| Test, all dates | 1,485,080 | 176 | 28,268 | 114,359 | 749,005 | 374,198 |
| Test, Nov 29 | 1,377,522 | 155 | 27,745 | 96,044 | 712,330 | 326,938 |
| Test, outside Nov 29 | 107,558 | 152 | 7,001 | 29,574 | 46,270 | 47,260 |

Support uses training history as the common reference for both holdouts. Repeat-allowed includes seen and unseen training-catalog items for warm listeners. Seen-pair repeats appeared in that listener's training history. Novel support requires the pair to be absent from their training history while the item remains in the training catalog. Unique listener–item pairs measure ranking relevance, and event counts preserve listening volume. Listener and pair counts across date slices can overlap.

| Scope | Repeat-allowed events / unique pairs / listeners | Seen-pair repeat events / unique pairs / listeners | Novel events / unique pairs / listeners |
| --- | --- | --- | --- |
| Validation | 41,877 / 24,595 / 134 | 36,718 / 21,034 / 129 | 5,159 / 3,561 / 109 |
| Test, all dates | 34,215 / 22,161 / 162 | 29,048 / 18,448 / 139 | 5,167 / 3,713 / 141 |
| Test, Nov 29 | 2,771 / 2,487 / 118 | 2,078 / 1,836 / 87 | 693 / 651 / 91 |
| Test, outside Nov 29 | 31,444 / 20,379 / 145 | 26,970 / 17,258 / 130 | 4,474 / 3,121 / 123 |

## Artifacts and verification

| Task | Delivered evidence |
| --- | --- |
| P03.1 | Versioned Arrow contract, owner-only atomic output, lineage and exclusion rules in [the preprocessing contract](../docs/phase03_preprocessing_contract.md). |
| P03.2 | Validated UTC and recording identifiers, normalized compatible types, and preserved nullable metadata. |
| P03.3 | Confirmed exact duplicates using stable event keys and preserved metadata-only candidates. Per-source exclusion ledgers reconcile. |
| P03.4 | Stored direct identity separately from frozen training aliases and verified leakage fixtures. |
| P03.5 | Published the private `splits-v1` bundle and manifest. The approved cutoffs are in `configs/data.yaml`. |
| P03.6 | Reloaded each artifact with `scripts/prepare_data.py --validate-only` and reproduced the counts and eligibility. See the [preprocessing notebook](../notebooks/02_data_preprocessing.ipynb) and [aggregate validation JSON](phase03_validation.json). |
| P03.7 | Prepared this report and recorded the split and approval-gate evidence in [Tracking.md](../Tracking.md) and [UPDATE.md](../UPDATE.md). |

| Private artifact | Rows | SHA-256 |
| --- | --- | --- |
| train.parquet | 6,549,970 | `a0bf9f8f9524e94eb8cb0edd80d781d1f842b6a4d29cc3e5882855ddca121058` |
| validation.parquet | 60,025 | `5ed0a849fcda96cefed716e15e2bf60ef78cad2c2fc02271856ce297c3168da3` |
| test.parquet | 1,485,080 | `493bbba8f598ced7e37f90b3e591e22fee422aaa16685aff3bb75d075ba4a1dd` |
| training_recording_aliases.parquet | 25,139 | `2b82972c939f669e64ce904bde20f5212cb589f2af7f07af6275ea6691cbd220` |

Cutoff manifest SHA-256 is `6229d4db2ac79ace1be1677b59e501fbb6d5714d2f0a184066565a4b1f08344e`. The private manifest records all five source checksums, per-file reconciliation, and configuration and artifact hashes. The validator confirmed every source row ordinal appears once in the retained or excluded outputs, with strict chronology, valid retained keys, and independently reproduced identity and novelty counts.

- P03.5 publication exited 0 in 31.56 seconds, with a 459,436 KiB peak RSS. Nine targeted tests passed in 6.91 seconds.
- P03.6 validation exited 0 in 34.39 seconds, with a 1,188,948 KiB peak RSS. Twelve targeted tests passed in 6.83 seconds with no failures or skips. The WSL notebook executed in 9.64 seconds with outputs cleared on disk.
- The build used the verified WSL CPython 3.12.9 environment. Row-level outputs and mappings are in owner-only WSL storage. The reports and notebook use aggregate counts.

## Full regression before owner approval

On 2026-12-10, `.venv/bin/python -B -m pytest -p no:cacheprovider -ra` ran the complete suite in the existing WSL CPython 3.12.9 environment. Pytest 9.2.0 collected **122 tests**. **122 passed, 0 failed, 0 skipped** in **38.22 seconds**, with exit code 0. This result is separate from the earlier 12-test targeted run. The frozen Phase 03 artifacts were reused.

## Risks carried forward

- **R-005, burst sensitivity.** November 29 accounts for **92.76%** of test events. Maintain separate burst and outside-burst denominators in later evaluation.
- **R-006, cold start and validation support.** **99.38%** of test listeners and **86.75%** of test items are cold relative to training. Validation includes just 170 listeners, of whom 134 have repeat-allowed support and 109 have novelty support. Preserve cold cohorts and report fallback support and metric denominators explicitly.
- **R-003 / R-007, release constraints.** Source provenance, consent and redistribution terms remain unresolved. Keep row-level artifacts private. Public release remains subject to the governance and disclosure gates.

**Owner decision requested** — Approve the completed Phase 03 evidence. Phase 04 requires separate authorization.
