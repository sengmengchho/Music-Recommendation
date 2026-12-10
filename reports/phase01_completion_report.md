# Phase 01 completion report — Foundation

**Project:** Music_Recommendation  
**Date:** 2026-12-08  
**Status:** 🟣 **IN_REVIEW** — third independent audit complete: **PASS WITH WARNINGS** (no P0/P1); REV3-01/REV3-02 P3 residuals await owner authorization  
**Scope:** P01.1–P01.9 plus review findings REV-01–REV-07  
**Verified environment:** WSL2 Ubuntu 26.04, CPython 3.12.9, uv 0.13.13  
**Next phase:** P02 is locked until this report is approved.

## 1. Executive summary

Phase 01 established a reproducible project environment and verified the foundation artifacts:

- WSL Ubuntu 26.04 with CPython 3.12.9 and an isolated `.venv`.
- All planned top-level dependencies import, including `implicit.als`; `pip check` reports no broken requirements.
- The five authorized extracted Parquet files are recorded in `reports/dataset_manifest.json`: 276,198,349 bytes, 8,095,075 rows, 30 fields, full SHA-256 values and verified footer metadata.
- Portable `data`, `models` and `evaluation` configs load through a validating loader that now fails closed on unsafe split or test-scoring settings and validates cross-file feature mappings.
- Setup documentation, ignore rules and the README were reconciled with the verified WSL environment.
- `tests/test_foundation.py` passes **32 tests** (latest full run recorded in §4.4).

An independent Phase 01 review returned **PASS WITH WARNINGS** with no P0/P1 findings. All seven review findings (REV-01–REV-07) were remediated and verified before the second audit: dependency evidence was reconciled, leakage-policy validation was enforced, documentation was aligned, test coverage was expanded, manifest provenance was clarified, report privacy was tightened and the `genre` cross-configuration was resolved. No raw data was modified, no models were trained, and no Phase 02 work was started.

The second independent read-only audit also returned **PASS WITH WARNINGS** and found no P0/P1 issues. It confirmed REV-01–REV-05 and REV-07 as resolved and REV-06 as substantially resolved, with two P3 privacy residuals: a bare WSL drive-mount path remained in two reports and the privacy regex missed that form (REV2-01), and `UPDATE.md` retained a historical local account-bearing Python path (REV2-02). Both are recorded in `Tracking.md` for owner decision; neither is a Phase 01 blocker.

The owner then authorized remediation of **REV2-01 and REV2-02 only**. Both are now fixed: the two report references were replaced with portable wording, the privacy test now checks Windows, WSL and Linux account paths, and the U-0003 account-bearing Python path was replaced with `<host-python-3.12>` under a narrowly authorized exception to the append-only history policy (U-0019). No other historical entry was rewritten.

The third independent read-only audit returned **PASS WITH WARNINGS** and found no P0/P1 issues. It confirmed REV2-01 and REV2-02 as resolved, but identified two new P3 residuals: host-specific mount references remain in `docs/environment_setup.md` and are outside the privacy scan (REV3-01), and the privacy regex has false negatives for inline-code Linux account paths and WSL-mounted account paths in ledgers (REV3-02). Both are open pending explicit owner authorization; they are not Phase 01 blockers.

## 2. Task results

| Task ID | Task | Status | Evidence / result |
|---|---|---|---|
| P01.1 | Inspect workspace, OS, interpreter, hardware, Git and existing files. | 🟢 VERIFIED | `reports/phase01_environment.md`; Windows 11 10.0.26300, Ryzen 7 6800HS (8C/16T), 16 GB RAM, Python 3.12.9, branch `TP` at `6d06618a`. |
| P01.2 | Create the planned directory structure and package initializers. | 🟢 VERIFIED | `configs/`, `docs/`, `notebooks/`, `scripts/`, `app/`, `tests/`, `src/` packages, `artifacts/`, `reports/`, data staging directories and `.gitkeep` placeholders. No existing file overwritten. |
| P01.3 | Create an isolated Python 3.11/3.12 environment and verify activation. | 🟢 VERIFIED | Initial Windows `.venv` used Python 3.12.9; after D-004 the verified environment is WSL `.venv` with CPython 3.12.9. |
| P01.4 | Resolve dependencies, record versions and verify imports/consistency. | 🟢 VERIFIED | `requirements.txt`, `requirements.lock` (128 packages), `pyproject.toml`; 12 top-level imports plus `implicit.als` pass; `pip check` exit 0. E-001 resolved; REV-01 addendum in `reports/phase01_dependencies.md`; U-0010. |
| P01.5 | Verify the five extracted Parquet files; record sizes, SHA-256, metadata, rows and schemas; document differences; do not use `data.zip`. | 🟢 VERIFIED | `scripts/generate_manifest.py` and `reports/dataset_manifest.json`; 5 files, 276,198,349 bytes, 8,095,075 rows, 30 fields, all SHA-256 values verified; schema differences documented; WSL2 provenance recorded in U-0014. |
| P01.6 | Set portable paths, seed, batch/resource settings and provisional split/model/evaluation defaults. | 🟢 VERIFIED | `configs/data.yaml`, `configs/models.yaml`, `configs/evaluation.yaml`, `src/config.py`; loader enforces chronological splitting, equal-timestamp grouping, frozen test scoring and content-field mappings; positive/negative tests pass; U-0011/U-0016. |
| P01.7 | Establish agent rules, setup docs and ignore rules; reconcile README with Plan/Tracking/UPDATE. | 🟢 VERIFIED | `docs/environment_setup.md`; README status/next action and roadmap reconciled; `AGENTS.md` WSL rule; `.gitignore` covers `.venv` and `.venv-win/`; Phase 01 reports redacted; U-0012/U-0015. |
| P01.8 | Implement and run foundation tests for paths, imports, config, manifest, metadata, counts and checksums. | 🟢 VERIFIED | `tests/test_foundation.py` → **32 passed in 31.13s** (final run); 0 failed, 0 skipped; exact interpreter, five-file inventory, live schemas, archive absence, `pip check`, leakage-policy, Git ignore and privacy-path checks; U-0013/U-0019/U-0020. |
| P01.9 | Write the phase report, update ledgers and request approval. | 🟢 VERIFIED | This updated report; `Tracking.md` and `UPDATE.md` reconciled; REV2-01/REV2-02 remediated; third independent audit completed with PASS WITH WARNINGS; owner decision pending. |

**Verified tasks:** 9 / 9 for Phase 01; **9 / 55** project-wide.  
**Phase state:** IN_REVIEW. No phase is approved.

## 3. Deliverables and changed files

| File / directory | Purpose |
|---|---|
| `requirements.txt` | Direct dependency pins for the verified stack. |
| `requirements.lock` | Exact resolved environment (128 packages) from the verified WSL `.venv`. |
| `pyproject.toml` | Project metadata, Python range and pytest configuration. |
| `configs/data.yaml` | Portable paths, authorized sources, row counts, processing limits, provisional split and identity settings. |
| `configs/models.yaml` | Popularity, content, Item-KNN, ALS and hybrid defaults; not tuned. |
| `configs/evaluation.yaml` | K=5/10/20, NDCG@10, metric list, cohorts and test-freeze policy. |
| `src/config.py` | YAML loading, validation, leakage-policy enforcement, cross-config checks and `load_all_configs()`. |
| `src/__init__.py` and subpackage `__init__.py` files | Package skeleton with docstrings only. |
| `scripts/generate_manifest.py` | Read-only manifest generator: sizes, SHA-256, footer metadata, schemas, first-batch readability and checks. |
| `reports/dataset_manifest.json` | Machine-readable P01.5 evidence; metadata and hashes only. |
| `reports/phase01_environment.md` | P01.1 host and workspace inventory. |
| `reports/phase01_dependencies.md` | P01.4 dependency evidence, historical E-001 blocker and WSL resolution addendum. |
| `tests/test_foundation.py` | 32 foundation tests covering paths, imports, config policy, live schemas, manifest, checksums, Git and privacy. |
| `docs/environment_setup.md` | Verified WSL setup, commands, verification and troubleshooting. |
| `AGENTS.md` | Added the WSL environment rule for future agents. |
| `README.md` | Reconciled status, WSL setup, schema differences and roadmap pointer. |
| `.gitignore` | Added `.venv-win/`; existing raw-data, artifact, cache and secret rules retained. |
| `Tracking.md`, `UPDATE.md` | Status, decisions, evidence and handoff ledgers. |

The Windows `.venv` was renamed to `.venv-win` and retained for reference; it is ignored by Git. The verified Linux `.venv` is also ignored.

## 4. Verification evidence

### 4.1 Environment and dependencies

| Check | Actual result |
|---|---|
| WSL distribution | Ubuntu 26.04 LTS |
| Python manager | uv 0.13.13 |
| Interpreter | CPython 3.12.9, `.venv/bin/python` |
| `sys.prefix` | project `.venv` |
| `base_prefix` | uv-managed CPython 3.12.9 |
| Activation | `source .venv/bin/activate`; `which python` resolves to `.venv/bin/python` |
| pip | 26.3 |
| `pip check` | exit 0; `No broken requirements found.` |

Top-level import matrix:

| Package | Version | Result |
|---|---:|---|
| pandas | 3.0.6 | ✅ |
| pyarrow | 26.0.1 | ✅ |
| numpy | 2.5.5 | ✅ |
| scipy | 1.18.1 | ✅ |
| scikit-learn | 1.9.1 | ✅ |
| implicit | 0.7.3 | ✅ |
| matplotlib | 3.11.2 | ✅ |
| streamlit | 1.68.0 | ✅ |
| PyYAML | 6.0.4 | ✅ |
| joblib | 1.6.0 | ✅ |
| pytest | 9.2.0 | ✅ |
| jupyter-core | 5.9.1 | ✅ |

`from implicit.als import AlternatingLeastSquares` succeeds. The earlier Windows failure (`DLL load failed while importing _als: An Application Control policy has blocked this file`) is documented in `reports/phase01_dependencies.md`; it is not present in the verified WSL environment.

### 4.2 Dataset manifest

Manifest: `reports/dataset_manifest.json`, generated `2026-12-06T12:33:25Z` with Python 3.12.9 and PyArrow 26.0.1 on WSL2.

| File | Size (bytes) | Rows | SHA-256 |
|---|---:|---:|---|
| `listenbrainz_2022_prepared.parquet` | 31,084,367 | 1,060,932 | `31dac56587bbfe974bec44269479532598db4adb2f02d3843d405e7131dbc522` |
| `listenbrainz_2023_prepared.parquet` | 36,557,752 | 1,260,390 | `82ced82ca638f577fb30a362e4d14d2cb5b7c8aa96d6a01f8608b2bd7237a242` |
| `listenbrainz_2024_prepared.parquet` | 39,505,942 | 1,461,927 | `3ca92ce73e0f55bed766b473eb519a5f5c137e7f5692ffea759600a320de8325` |
| `listenbrainz_2025_prepared.parquet` | 40,687,740 | 1,500,880 | `1ccceb8fcda0a503e9a0e7c6189db6408a8bda53c53a86090eb44f58d914d36d` |
| `listenbrainz_2026_prepared.parquet` | 128,362,548 | 2,810,946 | `0dbf3fc3104f04982869bc1fc9b635594d3d78b51604e8763bb53cb458a52304` |
| **Total** | **276,198,349** | **8,095,075** | — |

- 30 Arrow fields per file; field names identical across files.
- Footer metadata is readable and row counts match the authorized baseline.
- A five-row first batch from each file was read to prove readability; no full value scan was performed.
- P01.8 recomputes all five full SHA-256 values from disk and compares them to the manifest; all match. The earlier independent `Get-FileHash` cross-check also matched.
- `data.zip` is not required, was not recreated or downloaded, and no archive checksum was fabricated.

**Schema differences recorded:**

| Field | 2022–2025 | 2026 |
|---|---|---|
| `tags` | Arrow `null`; Parquet physical `INT32`, logical `Null` | Arrow `list<element: string>`; Parquet leaf `tags.list.element`, `BYTE_ARRAY`/`String` |
| `recording_mbid` | `string` | `large_string` |
| `spotify_reference` | `string` | `large_string` |

The Arrow `null` type for 2022–2025 does **not** prove null-only values. The physical `INT32` representation and actual values must be audited in Phase 02 before any harmonization.

### 4.3 Configurations

`src/config.py` validates each file and raises `ConfigError` with a field-specific message on failure. Verified values include:

- Seed: `42` in all three configs.
- Authorized sources: 5 files, 8,095,075 total rows, 30 fields per file.
- Processing: batch size 50,000; 4 workers; low-memory mode.
- Provisional split: 80% train / 10% validation / 10% test; `strategy` must be `chronological` and `group_equal_timestamps` must be true; cutoffs determined in Phase 03.
- Evaluation: K = 5, 10, 20; primary metric NDCG@10; `test_scoring` must be `frozen` until Phase 06.
- Content fields: every `models.content.text_fields` entry, including `genre`, must be mapped in `data.columns`; the loader enforces this across files.
- ALS defaults: 64 factors, regularization 0.05, alpha 40.0, 15 iterations, CPU, seed 42.
- Hybrid weights sum to 1.0; all defaults are provisional and untuned.

Negative tests confirm rejection of a bad split fraction, a random split strategy, missing or false equal-timestamp grouping, non-frozen test scoring, a missing seed, a mismatched row total, hybrid weights that do not sum to 1.0, unsorted K values and an unmapped content field. Relative paths resolve under the repository root.

### 4.4 Foundation tests

Command:

```bash
cd /path/to/music_recommendation   # repository root
source .venv/bin/activate
python -m pytest -q
```

Actual result:

```text
32 passed in 31.13s
```

Coverage:

| Area | Tests |
|---|---|
| Directories and package imports | 2 |
| Dependency imports, exact interpreter and venv check | 2 |
| Config loading, path resolution, leakage policy and negative cases | 12 |
| Manifest header, exact file inventory, live schemas and archive policy | 7 |
| Manifest checksums/sizes and Parquet footers | 2 |
| Git tracking, ignore rules and `pip check` | 4 |
| Report host-path and ledger account privacy | 1 |
| Setup documentation and dependency files | 2 |

The suite requires the verified WSL CPython 3.12.9 environment and Git; it fails rather than silently skipping when either is missing. No tests were skipped in the final run.

### 4.5 Documentation, privacy and Git

- `README.md` now uses WSL commands, documents the schema differences and points to `Plan.md`/`Tracking.md` as the authoritative roadmap and status.
- `docs/environment_setup.md` records the verified setup, verification commands and common issues.
- `AGENTS.md` tells future agents to use WSL and not to disable Smart App Control.
- `.gitignore` covers `.venv/`, `.venv-win/`, raw and staged data, artifacts, caches, credentials and local OpenCode files.
- The manifest contains metadata, schemas, counts and hashes only; the Phase 01 reports contain no raw event values, usernames or listening histories. Host-specific report paths, the account-bearing remote URL and the historical U-0003 Python path were redacted. The privacy test scans reports for Windows, WSL and Linux account paths, and scans the ledgers for account-bearing paths. A non-account WSL mount reference in historical U-0007 is preserved as required by the owner's instruction not to rewrite other entries. The third audit identified two remaining P3 test/documentation residuals: setup-doc mount references and privacy-test false negatives for inline-code/WSL-mounted account paths (REV3-01/REV3-02, open pending owner authorization).
- `git ls-files -- data/raw` returns no tracked Parquet files.
- Git: branch `TP`, HEAD `6d06618a`, one commit ahead of `origin/TP`; no commit, push, reset or GC was performed. The pre-existing modified submodule `../musicmatch-ai` was left untouched.

## 5. Phase gate checklist

| Gate criterion | Result | Evidence |
|---|---|---|
| Isolated environment works | 🟢 Pass | WSL `.venv`, CPython 3.12.9, activation and `pip check` verified. |
| Dependency imports pass | 🟢 Pass | 12 top-level imports plus `implicit.als`; 32-test suite passes. |
| Raw manifest matches authorized files and expected metadata | 🟢 Pass | 5 files, 30 fields, 8,095,075 rows, sizes and full SHA-256 verified. |
| Portable configs and tests pass | 🟢 Pass | Relative paths resolve under the project root; leakage policy and cross-config mappings enforced; 32 tests pass. |
| Raw data unchanged | 🟢 Pass | Read-only operations; hashes recorded in P01.5 and re-verified in P01.8. |
| Report complete | 🟢 Pass | This report plus `Tracking.md`/`UPDATE.md`. |
| Unresolved discrepancies | 🟢 None blocking | Schema differences are documented for P02/P03; no open P0/P1 issue. |
| Owner approval | ⚪ Pending | Requested below. |

## 6. Decisions and deviations

| ID | Decision / deviation | Reason | Status |
|---|---|---|---|
| D-004 | Use WSL Ubuntu 26.04 with CPython 3.12.9; keep Smart App Control enabled; retain the Windows environment as `.venv-win`. | Windows Application Control blocked the unsigned `implicit` ALS binary; WSL imports the full stack without weakening OS security. | 🟢 Owner-approved 2026-12-06 |
| — | Pin pandas 3.0.6 rather than 3.1.2. | 3.1.2 was blocked by the same Windows policy during the native attempt; 3.0.6 imports in both the Windows reference environment and WSL. | Recorded in P01.4 evidence |
| — | Add `requirements.lock` with 128 exact packages. | Direct pins alone do not capture transitive versions; the lock supports exact reproduction. | Implemented |
| — | Record Parquet physical `INT32`/`Null` for 2022–2025 `tags` alongside Arrow `null`. | Avoids incorrectly claiming null-only values before the Phase 02 value audit. | Implemented |
| — | Redact the U-0003 account-bearing Python path under a narrow append-only exception. | Owner authorized REV2-02 remediation only; the original event and technical meaning are preserved with a neutral placeholder, and U-0019 documents the change. | Implemented |
| — | Remove the README roadmap status column. | Prevents duplicate, drifting phase statuses; `Plan.md` and `Tracking.md` are authoritative. | Implemented |

No model training, tuning or test scoring was performed. Model and evaluation settings are provisional defaults only.

## 7. Issues, risks and limitations

| ID / area | Status | Impact and next action |
|---|---|---|
| E-001 — Windows `implicit` block | 🟢 Resolved | Owner selected WSL (D-004); `implicit.als` imports and `pip check` passes. Windows-native training remains unsupported. |
| R-002 — schema differences | 🟡 Open (P02/P03) | `tags` values, `recording_mbid`/`spotify_reference` `large_string`, and harmonization policy must be audited. Documented, not a Phase 01 blocker. |
| R-003 — provenance/licensing | 🟡 Open (P02.7) | Source provenance and redistribution rights are not verified; keep data private. |
| R-004 — cardinality/resources | 🟡 Open (P02) | Unique users/items, sparsity and full-scale resource cost are unknown; use batching and sparse structures. |
| REV2-01 — bare WSL mount path | 🟢 Resolved (P3) | The two report references were replaced with portable wording; the privacy test now catches bare WSL mount paths plus Windows and Linux account paths; U-0019. |
| REV2-02 — ledger account path | 🟢 Resolved (P3) | The U-0003 account-bearing Python path was replaced with `<host-python-3.12>` under the owner-authorized narrow exception; no other history entry was rewritten; U-0019. |
| REV3-01 — setup-doc mount paths | 🟡 Open (P3, owner decision) | `docs/environment_setup.md` still contains machine-specific mount references and a bare Windows drive; docs are outside the privacy scan. Replace with portable wording and extend the scan; owner authorization required. |
| REV3-02 — privacy-test false negatives | 🟡 Open (P3, owner decision) | The privacy regex misses inline-code Linux account paths and WSL-mounted account paths in ledgers. Broaden the patterns, add synthetic positive cases and preserve the U-0007 non-account exception; owner authorization required. |
| No value-level audit | Limitation | The manifest verifies files, counts and schemas, not data quality or unique-event counts. Phase 02 must inspect actual values. |
| WSL mounted-drive I/O | Limitation | Cross-filesystem I/O is slower; the 32-test run took 31.13s, including full hashing. Keep processing batched. |
| Windows `.venv-win` | Housekeeping | 820 MB reference environment retained and ignored; may be removed later with owner approval. |

No open P0 or P1 issues remain. R-002–R-004 are planned Phase 02 investigations, not confirmed defects. REV2-01 and REV2-02 are remediated. REV3-01 and REV3-02 are P3 residuals awaiting explicit owner authorization; they do not block the Phase 01 gate.

## 8. Phase 02 readiness

Phase 02 remains **LOCKED**. If this report is approved, the next authorized work is the dataset audit and EDA:

- Scan all five files with projected columns and bounded batches.
- Audit timestamps, identifiers, `tags` values, duplicates, metadata conflicts, coverage and provenance.
- Quantify unique users/items, sparsity and resource requirements.
- Propose cleaning, identity and temporal-split policies for owner approval.

No Phase 02 code, notebooks or outputs have been created.

## 9. Requested owner decision

Please review this report and choose one:

1. **Approve Phase 01** and authorize Phase 02 to begin at P02.1.
2. **Request changes** within Phase 01; the phase returns to IN_PROGRESS and the fix-first queue is updated.
3. **Defer approval** with specific conditions.

Approval is not implied by this report. Phase 02 will not start until the owner explicitly approves Phase 01 and authorizes the next phase.

REV2-01 and REV2-02 are remediated. The third independent audit is complete with **PASS WITH WARNINGS**; please decide whether to authorize remediation of the two remaining P3 residuals (REV3-01 and REV3-02) or accept/defer them before approving Phase 01.

## 10. Evidence index

| Evidence | Path |
|---|---|
| Host/workspace inventory | `reports/phase01_environment.md` |
| Dependency and E-001 evidence | `reports/phase01_dependencies.md` |
| Dataset manifest | `reports/dataset_manifest.json` |
| Completion report | `reports/phase01_completion_report.md` |
| Foundation tests | `tests/test_foundation.py` |
| Configs and loader | `configs/data.yaml`, `configs/models.yaml`, `configs/evaluation.yaml`, `src/config.py` |
| Manifest generator | `scripts/generate_manifest.py` |
| Setup guide | `docs/environment_setup.md` |
| Dependency pins | `requirements.txt`, `requirements.lock`, `pyproject.toml` |
| Live status and history | `Tracking.md`, `UPDATE.md` |
