# Music_Recommendation — Update Log

**Initialized:** 2026-12-03 | **Plan version:** 1.0

This file is the chronological, append-only record of project changes. `README.md` defines scope, `Plan.md` defines tasks and acceptance criteria, and `Tracking.md` records current state. Use this log to explain what changed, why it changed, how it was verified and what remains to be done. Do not delete old entries; append a correction if necessary.

## 1. Latest status

| Field | Current value |
|---|---|
| Latest entry | U-0077 |
| Active phase | P06A.1 accepted. P06A.2 authorization proposal ready. Phase 06 closed and Phase 07 locked |
| Phases approved | 6 / 7 |
| Tasks verified | 48 / 55 |
| Implementation state | P06A.1 owner acceptance recorded. P06A.2 proposal only. Frozen Phase 06 remains the reference |
| Tests | P06A.1 targeted 6 passed in 7.66s. Documentation and frozen SHA-256 checks passed |
| Next task | Await separate explicit P06A.2 source and task authorization. Phase 07 locked |

The latest-status table is a mutable summary; the entries below are append-only. Update this summary after every new entry. Keep it consistent with Tracking.md.

## 2. Update policy for the coding agent

1. Read README, Plan, Tracking, UPDATE and AGENTS (if present) at the start of each session.
2. Record one entry after each completed task, failed verification, material decision, blocker resolution or owner approval. Group closely related changes if the task IDs and evidence remain clear.
3. Use sequential IDs (`U-0002`, `U-0003`, etc.), actual local timestamps with timezone, and Plan task IDs (e.g. `P01.1`). Use `PLAN` for planning changes not tied to execution.
4. List files created, modified, removed or renamed with relative paths. Explain why the change was made and any behavior/configuration differences. Never claim files changed if they did not.
5. Record actual commands, exit codes, test counts, data counts, artifact locations and fingerprints when relevant. Use NOT RUN / NOT MEASURED for missing evidence; do not report invented results.
6. Note risks, unresolved issues, scope changes and deviations. Include the explicit owner decision for phase approval; do not self-approve. Never start an unauthorized phase.
7. Update Tracking.md task and phase statuses and the handoff section. Append corrections as new entries referencing the original update ID.
8. Keep secrets, raw listener identifiers and private records out of the log. Do not commit or push without explicit owner authorization.

## 3. Implementation history (oldest first)

### U-0001 — Project control documents initialized

**Date:** 2026-12-03 (Asia/Phnom_Penh)  
**Scope:** PLAN / Phase 01 preparation  
**Author:** ChatGPT (planning)  
**Status:** Documentation drafted; no implementation verified

**Summary:** Created the three requested project control documents for the new ListenBrainz-based project, aligned with the existing README and the previously discussed Phase 01 agent instructions. Defined a seven-phase roadmap with 55 task IDs, phase gates, reproducible evidence requirements and handoff instructions.

| Change type | File | Description |
|---|---|---|
| Added | `Plan.md` | Seven-phase implementation plan with task IDs, deliverables and acceptance gates |
| Added | `Tracking.md` | Matching task ledger, phase dashboard, risk register, model tracker and approval history |
| Added | `UPDATE.md` | Append-only implementation log and reusable entry template |

**Inputs reviewed:** existing `README.md` and archive entry inventory from `data.zip`. The README's previously reported footer counts are 8,095,075 rows across five Parquet files. The current planning session rechecked archive file names/paths, not the full event values or Parquet footer counts. No changes were made to the raw archive or README.

**Decisions:** keep root-level control documents; use mandatory phase approval and per-task verification; make detailed task IDs consistent across plan, tracker and future log entries. Proposed evaluation defaults remain provisional until validated. Existing source data, model artifacts and local environment are not assumed to be ready.

**Verification:**

| Check | Result |
|---|---|
| Source README accessible | Reviewed |
| ZIP inventory | Five expected Parquet paths observed |
| Task IDs and tracker alignment | Verified by document consistency check during file generation |
| Local implementation tests | NOT RUN |
| Full data audit | NOT RUN |
| Models and metrics | NOT RUN |

**Open risks:** local environment and workspace state unknown; `tags` schema difference; unverified dataset provenance/licensing and user/item cardinality. See Tracking.md risk register.

**Git activity:** none performed in this planning session.

**Owner approval:** no implementation phase approved. Phase 01 may begin after authorization.

**Next action:** place the files in the `Music_Recommendation/` repository root, authorize Phase 01 and inspect the actual workspace (P01.1).

### U-0002 — Phase 00 dataset-source decision and safety remediation

**Date/time:** 2026-12-06 18:12 +07:00  
**Scope:** PLAN / Phase 00 remediation  
**Author:** Owner decision recorded by coding agent  
**Status:** VERIFIED

**Summary:** The owner confirmed that the five Parquet files already extracted into `data/raw/` are the authorized source dataset and approved direct use of those files instead of the original `data.zip`. Updated README, Plan, Tracking, AGENTS and the reviewer checklist; revised P01.5 to verify and hash the extracted files; removed the missing-archive blocker. Also removed the raw data from Git tracking and local branch history without deleting the working-tree files, included the safety/config changes in the amended local commit, and hardened OpenCode read/edit permissions.

| Change type | File | Description |
|---|---|---|
| Modified | `README.md` | Authorized extracted-file baseline; removed ZIP extraction requirement; aligned phase statuses; documented metadata check and revised next action |
| Modified | `Plan.md` | Revised P01.5 acceptance to raw Parquet verification; removed archive dependency from source baseline, gate and immediate action |
| Modified | `Tracking.md` | Revised P01.5 row; added D-003 owner decision; recorded pre-development metadata check, Python 3.14.5 risk, confirmed `tags` footer difference and remediation handoff |
| Modified | `AGENTS.md` | Replaced `data.zip` baseline with the authorized extracted files; removed archive-extraction requirements |
| Modified | `opencode.json` | Added read/edit denylists for credentials, service accounts and secrets; retained example-file allowances |
| Modified | `.opencode/agents/reviewer.md` | Aligned P01 review focus with raw Parquet verification and no archive checksum; added credential/service-account/secrets read denylists |
| Modified | `UPDATE.md` | Recorded this decision and remediation entry |
| Added to Git | `.gitignore` | Versioned ignore rules for raw data, environments, secrets, artifacts and local OpenCode files |
| Added to Git | `AGENTS.md`, `opencode.json`, `.opencode/agents/reviewer.md` | Versioned project controls and agent configuration |
| Git index/history | `data/raw/*.parquet` (five files) | Removed from tracking and local branch history; working-tree files preserved unchanged |

**Implementation details:**
- The five authorized files remain in `data/raw/` with their original sizes: 31,084,367; 36,557,752; 39,505,942; 40,687,740; 128,362,548 bytes.
- P01.5 now requires SHA-256, file sizes, Parquet metadata/readability, 8,095,075 rows, 30 fields, schema differences and `reports/dataset_manifest.json`; it explicitly forbids requiring, recreating, downloading or checksumming `data.zip`.
- The owner decision is recorded as D-003 in `Tracking.md`.
- Phase 01 has not started; no P01 task status was changed and no 55-task/7-phase ID was altered.

**Verification:**

| Command or check | Actual result / exit code | Evidence path |
|---|---|---|
| `git ls-files -- music_recommendation/data/raw` | 0 tracked files after index removal | local Git index |
| `git check-ignore -v music_recommendation/data/raw/listenbrainz_2022_prepared.parquet` | matched `.gitignore:6:/data/raw/**` | `.gitignore` |
| Five Parquet files present | 5 files; sizes unchanged from pre-remediation listing | `data/raw/` |
| `git hash-object` on five Parquet files | all five match the pre-removal blob hashes; working files byte-identical | `data/raw/` |
| `git rev-list --objects --all` / `--remotes` filtered for `data/raw` | no matches; raw data reachable from no local or remote-tracking ref | local Git refs |
| `git branch -a --contains f612750e` | no branch contains the old raw-data commit; only reflog retains it | local Git reflog |
| `python -m json.tool opencode.json` | exit 0 | `opencode.json` |
| `opencode debug config` | loaded project config; permissions present | `opencode.json` |
| `opencode debug agents` | `reviewer` listed | `.opencode/agents/reviewer.md` |
| Phase 01 tests | NOT RUN — Phase 01 not authorized | — |
| P01.5 manifest | NOT GENERATED — deferred to authorized P01.5 | — |

**Data/artifact changes:** No raw Parquet content was changed or deleted. SHA-256 values and `reports/dataset_manifest.json` are intentionally deferred to P01.5. No archive checksum was created.

**Decisions and deviations:** Owner approved the extracted files as the authorized source and waived the original ZIP requirement. The local Git branch was rewritten to remove raw data before any push. No push was performed.

**Issues and limitations:** The push-safety issue is resolved at branch/index level. Old raw-data objects may remain in the local Git object database/reflog until an owner-authorized cleanup; they are not reachable from the current branch. Exact OpenCode 2.4.3 runtime compatibility remains unverified because the installed binary is 2.4.5.

**Git activity:** Removed the five Parquet files from the index and amended the local commit so the branch no longer contains them; included the Phase 00 documentation, `.gitignore`, `opencode.json`, `AGENTS.md` and reviewer configuration in the amended commit. No push was performed.

**Tracking changes:** P01.5 description revised; D-003 added; R-001/R-002 evidence notes updated; no task status changes; verified tasks remain 0/55; P01 remains READY; P02–P07 remain LOCKED.

**Owner approval:** Dataset-source decision explicitly approved 2026-12-06. Phase 01 is not authorized.

**Next action:** Await explicit Phase 01 authorization, then start P01.1. Do not start any Phase 01 task before that approval.

### U-0003 — Phase 01 authorized; P01.1 workspace inspection verified

**Date/time:** 2026-12-06 18:56 +07:00  
**Scope:** P01.1 / APPROVAL  
**Author:** Owner approval recorded by coding agent  
**Status:** VERIFIED

**Summary:** The owner approved Phase 00 and explicitly authorized Phase 01, with Python 3.12.9, the currently selected free model, no model pinning and no Git garbage collection. P01.1 inspected the workspace, OS, hardware, interpreter, Git state and existing files, and recorded the environment inventory and risks.

| Change type | File | Description |
|---|---|---|
| Added | `reports/phase01_environment.md` | P01.1 environment inventory and risk record |
| Modified | `Tracking.md` | P01 marked IN_PROGRESS; P01.1 marked VERIFIED; dashboard and handoff updated |
| Modified | `UPDATE.md` | Owner authorization and P01.1 entry |

**Verification:**

| Check | Actual result |
|---|---|
| OS | Windows 11 Home Single Language, 10.0.26300, 64-bit |
| CPU | AMD Ryzen 7 6800HS, 8 cores / 16 logical processors |
| RAM | 16,003,904 KB total; 3,581,140 KB free at inspection |
| Disk | D: 139,438,219,264 bytes free; C: 30,454,325,248 bytes free |
| Python | 3.12.9 at `<host-python-3.12>` (host path redacted) |
| Git | Branch `TP`, HEAD `6d06618a`; only pre-existing `../musicmatch-ai` submodule modification |
| Existing project files | Control documents, `opencode.json`, `.gitignore`, reviewer agent and five raw Parquet files only |

**Issues and limitations:** Free physical RAM was ~3.42 GiB at inspection; full-scale modeling remains CPU-first, batched and sparse. The global Python 3.12 lacks several planned packages; the isolated environment is next. No Phase 02 work has started.

**Git activity:** None. No commit, push, reset or GC. Phase 01 files remain uncommitted for owner review.

**Tracking changes:** P01 is IN_PROGRESS; P01.1 is VERIFIED; tasks verified 1/55; Phase 01 remains unauthorized for approval until the phase report is reviewed.

**Next action:** P01.2 — create the planned directory structure and package initializers without overwriting user work.

### U-0004 — P01.2 directory skeleton and P01.3 isolated Python 3.12.9 environment

**Date/time:** 2026-12-06 19:15 +07:00  
**Scope:** P01.2 / P01.3  
**Author:** Coding agent  
**Status:** VERIFIED

**Summary:** Created the planned repository directories and package initializers without overwriting existing owner files. Created a project-local `.venv` with CPython 3.12.9 and verified the interpreter, `sys.prefix`, PowerShell activation and pip upgrade.

| Change type | File | Description |
|---|---|---|
| Added | `configs/`, `docs/`, `notebooks/`, `scripts/`, `app/`, `tests/`, `src/`, `artifacts/`, `reports/`, `data/interim/`, `data/processed/`, `data/quarantine/` | Planned README directory skeleton |
| Added | `src/__init__.py`, `src/data/__init__.py`, `src/preprocessing/__init__.py`, `src/features/__init__.py`, `src/models/__init__.py`, `src/evaluation/__init__.py`, `src/serving/__init__.py` | Package docstrings only; no implementation claimed |
| Added | `.gitkeep` placeholders in empty data/artifact/notebook/app/report directories | Preserve empty directories without inventing modules |
| Added (local, ignored) | `.venv/` | Isolated CPython 3.12.9 environment; not committed |

**Verification:**

| Command or check | Actual result / exit code | Evidence path |
|---|---|---|
| `py -3.12 -m venv .venv` | exit 0 | `.venv/` |
| `.venv\Scripts\python.exe -c "..."` | Python 3.12.9; `sys.prefix` = project `.venv`; base prefix = global Python312 | shell output |
| PowerShell `Activate.ps1` then `python --version` | Python 3.12.9; `Get-Command python` resolved to `.venv\Scripts\python.exe` | shell output |
| `python -m pip install --upgrade pip` | pip 24.3.1 → 26.3 | `.venv/` |

**Issues and limitations:** The dependency install in P01.4 exposed the Windows Application Control blocker recorded in U-0005.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P01.2 and P01.3 marked VERIFIED; verified count 3/55 at this point; P01.4 active.

**Owner approval:** Not requested; within authorized Phase 01.

**Next action:** P01.4 — resolve dependencies and verify imports.

### U-0005 — P01.4 dependency blocker: Windows Smart App Control blocks implicit ALS

**Date/time:** 2026-12-06 19:15 +07:00  
**Scope:** P01.4  
**Author:** Coding agent  
**Status:** BLOCKED — E-001

**Summary:** Installed the planned stack into `.venv`. All top-level packages import except `implicit==0.7.3`, whose `_als` extension is blocked by Windows Smart App Control. `pandas 3.1.2` was also blocked and was downgraded to 3.0.6. A temporary WSL Ubuntu test with CPython 3.12.9 imported the full stack, including `implicit` and `AlternatingLeastSquares`.

| Change type | File | Description |
|---|---|---|
| Added | `reports/phase01_dependencies.md` | Import matrix, exact error, attempts, WSL result and environment options |
| Modified (local, ignored) | `.venv/` | Installed pinned candidate versions; `implicit` installed but not importable |

**Verification:**

| Command or check | Actual result / exit code | Evidence path |
|---|---|---|
| `pip install pandas pyarrow numpy scipy scikit-learn implicit matplotlib jupyter streamlit PyYAML joblib pytest` | Completed; `pip check` exit 0, `No broken requirements found.` | `.venv/` |
| Import matrix (Windows) | pyarrow, numpy, scipy, scikit-learn, matplotlib, streamlit, yaml, joblib, pytest, pandas 3.0.6, jupyter_core: OK; `implicit`: FAIL | `reports/phase01_dependencies.md` |
| `implicit` import | `ImportError: DLL load failed while importing _als: An Application Control policy has blocked this file.` | `reports/phase01_dependencies.md` |
| `pandas 3.1.2` import | Blocked at `_libs/tslibs/offsets...pyd`; downgrade to 3.0.6 imported OK | shell output |
| `pip download implicit==0.6.2/0.7.1 --only-binary=:all:` | No CPython 3.12 Windows wheel | shell output |
| WSL Ubuntu 26.04 + uv + CPython 3.12.9 test venv | `implicit 0.7.3`, `pandas 3.0.6`, `pyarrow 26.0.1` imported; `from implicit.als import AlternatingLeastSquares` OK | `reports/phase01_dependencies.md` |

**Data/artifact changes:** None. No requirements lock was finalized because the dependency set depends on the environment decision.

**Decisions and deviations:** Proposed decision D-004: use WSL Ubuntu 26.04 with CPython 3.12.9. Alternatives: Windows + custom ALS, Windows + disable Smart App Control (not recommended), or a dual environment. Owner decision required.

**Issues and limitations:** E-001 is P1 and blocks P01.4 and Phase 01 acceptance. The OS policy was not changed. `pip check` cannot detect this runtime block.

**Git activity:** None.

**Tracking changes:** P01.4 marked BLOCKED; E-001 added; R-001/R-002 updated; D-004 proposed; verified count remains 3/55 at this point (P01.5 follows in U-0006).

**Owner approval:** Environment decision pending.

**Next action:** Owner selects Option A/B/C/D; then complete P01.4.

### U-0006 — P01.5 extracted Parquet manifest verified

**Date/time:** 2026-12-06 19:15 +07:00  
**Scope:** P01.5  
**Author:** Coding agent  
**Status:** VERIFIED

**Summary:** Added a reproducible manifest generator and verified the five authorized extracted Parquet files using footer metadata, streaming SHA-256 and a tiny first-batch read. The manifest records the extracted files as the source baseline and does not require or checksum `data.zip`.

| Change type | File | Description |
|---|---|---|
| Added | `scripts/generate_manifest.py` | Read-only manifest generator: sizes, SHA-256, footer metadata, Arrow/Parquet schemas, first-batch readability and checks |
| Added | `reports/dataset_manifest.json` | Machine-readable P01.5 evidence; no event values or usernames |

**Verification:**

| Command or check | Actual result / exit code | Evidence path |
|---|---|---|
| `.venv\Scripts\python.exe scripts\generate_manifest.py` | exit 0; all manifest checks passed | `reports/dataset_manifest.json` |
| File count / names | 5 expected files; no unexpected or missing names | manifest `checks` |
| Sizes | 276,198,349 bytes total; manifest size equals independent PowerShell size sum | manifest `totals` |
| Rows | 8,095,075 total; per-file counts match the authorized baseline | manifest `checks` |
| Fields | 30 Arrow fields per file; field names identical across files | manifest `schema_comparison` |
| SHA-256 | All five full hashes match independent `Get-FileHash` output | manifest `files[].sha256` |
| Readability | First batch read successfully from every file; no full scan | manifest `files[].readability_check` |
| Schema differences | `tags`: INT32/Null (2022–2025) vs list<string> (2026); `recording_mbid` and `spotify_reference`: string vs large_string (2026) | manifest `schema_comparison.differences` |
| `data.zip` | Not required, not recreated, not downloaded, not checksummed | manifest `source_baseline.archive` |

**Data/artifact changes:** The manifest is 36,414 bytes and contains metadata only. Raw Parquet files were read, not modified; `data/raw` remains unchanged.

**Decisions and deviations:** None. The manifest records `tags` as Arrow `null` for 2022–2025 but also records the physical Parquet `INT32`/`Null` representation, so this is not treated as proof of null-only values; value-level audit remains P02.

**Issues and limitations:** The 2026 `large_string` differences for `recording_mbid` and `spotify_reference` must be harmonized or explicitly handled in P02/P03. No value-level audit was performed.

**Git activity:** None.

**Tracking changes:** P01.5 marked VERIFIED; verified count 4/55; dataset verification snapshot updated.

**Owner approval:** Not requested; within authorized Phase 01.

**Next action:** Resolve E-001 with the owner, then continue P01.4 and P01.6–P01.9.

### U-0007 — P01.4 WSL environment verified; E-001 resolved

**Date/time:** 2026-12-06 19:30 +07:00  
**Scope:** P01.4 / DECISION  
**Author:** Owner decision recorded by coding agent  
**Status:** VERIFIED

**Summary:** The owner selected WSL Ubuntu 26.04 with CPython 3.12.9 (D-004). Installed uv 0.13.13, created the project `.venv`, installed the pinned stack and verified every top-level import, including `implicit.als`. The Windows `.venv` was renamed to `.venv-win` and remains available for reference; Smart App Control was not changed.

| Change type | File | Description |
|---|---|---|
| Renamed (local, ignored) | `.venv` → `.venv-win` | Preserve the Windows environment for reference; no deletion |
| Added (local, ignored) | `.venv/` | Linux CPython 3.12.9 environment created with uv |
| Added | `requirements.txt` | Direct dependency pins |
| Added | `requirements.lock` | Exact 128-package resolved environment from `pip freeze` |
| Added | `pyproject.toml` | Project metadata, Python range and pytest configuration |
| Modified | `.gitignore` | Ignore `.venv-win/` |
| Modified | `Tracking.md` | D-004 approved; P01.4 verified; E-001 resolved |

**Verification:**

| Command or check | Actual result | Evidence |
|---|---|---|
| `uv --version` | 0.13.13 | shell output |
| `uv python install 3.12.9` | CPython 3.12.9 installed | shell output |
| `.venv/bin/python --version` | Python 3.12.9 | shell output |
| `sys.prefix` / `base_prefix` | project `.venv` / uv-managed CPython 3.12.9 | shell output |
| `source .venv/bin/activate; which python` | `.venv/bin/python` | shell output |
| Import matrix | pandas 3.0.6, pyarrow 26.0.1, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, implicit 0.7.3, matplotlib 3.11.2, streamlit 1.68.0, PyYAML 6.0.4, joblib 1.6.0, pytest 9.2.0, jupyter-core 5.9.1: all OK | shell output |
| `from implicit.als import AlternatingLeastSquares` | OK | shell output |
| `python -m pip check` | exit 0; `No broken requirements found.` | shell output |
| `requirements.lock` | 128 pinned packages | file |

**Issues and limitations:** The Windows native environment remains unusable for `implicit` because of Smart App Control; this is documented and the owner selected WSL. The WSL venv is on `/mnt/d`; installs may show a hardlink-to-copy warning, which is expected. No raw data was modified.

**Git activity:** None.

**Tracking changes:** D-004 approved; P01.4 VERIFIED; E-001 resolved; R-001 resolved; verified count 5/55.

**Owner approval:** D-004 approved 2026-12-06.

**Next action:** P01.6 configuration and validation.

### U-0008 — P01.6 portable configs and validated loader implemented

**Date/time:** 2026-12-06 19:30 +07:00  
**Scope:** P01.6  
**Author:** Coding agent  
**Status:** IMPLEMENTED — tests pending P01.8

**Summary:** Added `configs/data.yaml`, `configs/models.yaml`, `configs/evaluation.yaml` and `src/config.py`. The loader validates required keys, types, row totals, split fractions, K values, model defaults and hybrid weights, and resolves relative paths against the repository root.

| Change type | File | Description |
|---|---|---|
| Added | `configs/data.yaml` | Paths, sources, columns, processing, provisional split and identity settings |
| Added | `configs/models.yaml` | Popularity, content, Item-KNN, ALS and hybrid defaults |
| Added | `configs/evaluation.yaml` | K=5/10/20, NDCG@10, metrics, cohorts and test-freeze policy |
| Added | `src/config.py` | YAML loading, validation, path resolution and `load_all_configs()` |

**Verification:**

| Check | Actual result |
|---|---|
| `.venv/bin/python` with `PYTHONPATH=.` loading all configs | exit 0; all three loaded |
| Seeds | 42 in data/models/evaluation |
| Expected sources | 5 files; 8,095,075 rows |
| Evaluation K | [5, 10, 20] |
| ALS factors | 64 |
| Path resolution | raw_dir and manifest resolve under the repository root |

**Issues and limitations:** Negative-path tests (bad fraction, missing key, mismatched row totals) are pending P01.8. Defaults are provisional and not tuned.

**Git activity:** None.

**Tracking changes:** P01.6 IMPLEMENTED; verified count remains 5/55; P01.7 next.

**Owner approval:** Not requested; within authorized Phase 01.

**Next action:** P01.7 setup docs and README reconciliation.

### U-0009 — P01.7–P01.9 setup docs, foundation tests and Phase 01 report

**Date/time:** 2026-12-06 19:55 +07:00  
**Scope:** P01.7, P01.8, P01.9  
**Author:** Coding agent  
**Status:** VERIFIED — Phase 01 submitted for owner review

**Summary:** Documented the verified WSL environment, reconciled README/AGENTS with the WSL decision and current schema findings, added the foundation test suite and wrote the Phase 01 completion report. All 20 foundation tests pass. Phase 01 is now IN_REVIEW; no phase is approved and Phase 02 remains locked.

| Change type | File | Description |
|---|---|---|
| Added | `docs/environment_setup.md` | Verified WSL setup, dependency install, checks, troubleshooting and host relationship |
| Modified | `README.md` | WSL setup commands, current status, schema differences, verified manifest, roadmap pointer |
| Modified | `AGENTS.md` | Added the WSL CPython 3.12.9 rule and Smart App Control constraint |
| Added | `tests/test_foundation.py` | 20 tests: paths, imports, config positive/negative cases, manifest, full SHA-256, Parquet footers, Git tracking, docs |
| Added | `reports/phase01_completion_report.md` | Phase 01 report with results, evidence, gate checklist, risks and owner decision request |
| Modified | `Tracking.md` | P01.6–P01.9 verified; P01 9/9 IN_REVIEW; dashboard 9/55; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Command or check | Actual result | Evidence |
|---|---|---|
| `python scripts/generate_manifest.py` | 5 files, 8,095,075 rows, all checks passed | `reports/dataset_manifest.json` |
| `python -m pytest -q` | 20 passed in 24.93s; 0 failed, 0 skipped | shell output |
| Full SHA-256 recomputation in tests | All five hashes match the manifest | test suite |
| Config positive load | data/models/evaluation load with seeds 42 | test suite |
| Config negative cases | 5 invalid configurations rejected with `ConfigError` | test suite |
| Raw-data Git tracking | `git ls-files -- data/raw` shows no Parquet files | test suite |
| Documentation checks | WSL commands present; duplicate roadmap status removed | test suite |

**Issues and limitations:** The initial test run took 27.08s and the post-regeneration run 24.93s; both passed 20 tests. Full value-level data audit, provenance and cardinality remain Phase 02 work. Model and evaluation values are provisional defaults, not tuned results.

**Git activity:** None. No commit, push, reset or GC. Phase 01 files remain uncommitted for owner review.

**Tracking changes:** P01.7–P01.9 VERIFIED; P01 9/9 IN_REVIEW; tasks verified 9/55; test execution 20 passed.

**Owner approval:** Requested for Phase 01; not granted by the agent. See `reports/phase01_completion_report.md` Section 9.

**Next action:** Owner reviews the Phase 01 report and either approves Phase 01 and authorizes Phase 02, requests changes, or defers. Stop here.

### U-0010 — REV-01 dependency evidence reconciled

**Date/time:** 2026-12-08 18:21 +07:00  
**Scope:** P01.4 / REV-01  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Updated `reports/phase01_dependencies.md` to mark E-001 resolved while preserving the historical Windows Smart App Control failure. Added a resolution addendum with the WSL Ubuntu 26.04 environment, CPython 3.12.9, installed versions, successful `implicit.als` import, `pip check`, dependency lock/configuration and UPDATE references. Redacted host-specific paths and account details from the report.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_dependencies.md` | Status changed from BLOCKED to RESOLVED; historical blocker retained; WSL resolution addendum added; host paths redacted |
| Modified | `Tracking.md` | REV-01 recorded resolved; current-state sentence updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| WSL interpreter | CPython 3.12.9; project `.venv` prefix |
| Imports | 12 top-level dependencies plus `implicit.als.AlternatingLeastSquares` succeed |
| `python -m pip check` | `No broken requirements found.` |
| Report status | Top-level status RESOLVED; §3 historical failure preserved; §6 addendum present |
| Path privacy | No host-specific absolute paths remain in the report |

**Issues and limitations:** The Windows-native `implicit` limitation remains documented; use WSL. No raw data or models were touched.

**Git activity:** None.

**Tracking changes:** REV-01 resolved; verified task count remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** REV-02 leakage-policy validation.

### U-0011 — REV-02 leakage-policy validation enforced

**Date/time:** 2026-12-08 18:24 +07:00  
**Scope:** P01.6 / REV-02  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Strengthened `src/config.py` so unsafe split/evaluation settings fail closed. `data.split.strategy` must equal `chronological`, `data.split.group_equal_timestamps` must be true, and `evaluation.split.test_scoring` must equal `frozen`. Added an explicit cross-config check for content fields and seeds; this caught the missing `genre` mapping, which was added to `configs/data.yaml` because the field exists in all five schemas.

| Change type | File | Description |
|---|---|---|
| Modified | `src/config.py` | Exact leakage-policy checks; cross-config field/seed validation |
| Modified | `configs/data.yaml` | Added documented `genre: genre` mapping; columns identified as a partial selection |
| Modified | `tests/test_foundation.py` | Negative tests for random split, missing grouping, false grouping and non-frozen test scoring |
| Modified | `Tracking.md` | REV-02 recorded resolved |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| Config test selection | `pytest -k config` → 11 passed, 13 deselected in 1.88s |
| Random split | Rejected with `ConfigError` requiring `chronological` |
| Missing equal-timestamp grouping | Rejected with `ConfigError` naming the key |
| False equal-timestamp grouping | Rejected with `ConfigError` requiring true |
| Non-frozen test scoring | Rejected with `ConfigError` requiring `frozen` |
| Valid configs | Still load with seeds 42, 5 sources, 8,095,075 rows and K=5/10/20 |

**Issues and limitations:** The cross-config check exposed the `genre` mismatch, which is resolved by the explicit mapping; full REV-07 documentation follows. The policies remain provisional values but are now enforced.

**Git activity:** None.

**Tracking changes:** REV-02 resolved; verified count remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** REV-03 documentation consistency.

### U-0012 — REV-03 documentation status reconciled

**Date/time:** 2026-12-08 18:27 +07:00  
**Scope:** P01.7 / REV-03  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Removed the obsolete instruction to authorize Phase 01, updated the README status and next action, made the Phase 02 lock explicit, aligned Tracking’s active task and current-state text, and removed resolved R-001 from the active risk order. Progress remains 9/55 verified and P01 remains 9/9 IN_REVIEW.

| Change type | File | Description |
|---|---|---|
| Modified | `README.md` | Status and next action reconciled; portable repository path; Phase 02 lock explicit |
| Modified | `docs/environment_setup.md` | Replaced host-specific path with a portable repository path |
| Modified | `Tracking.md` | Active task/current state aligned; resolved R-001 removed from active risk order; REV-03 recorded |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| Stale Phase 01 authorization text | Not present in README/Tracking |
| Phase state | P01 9/9 IN_REVIEW; 0/7 phases approved |
| Task progress | 9/55 verified, unchanged |
| Phase 02 | Explicitly LOCKED in README and Tracking |
| R-001 | Retained only as resolved history; not in active risk order |
| Documentation grep | No stale “P01.9 report is pending” or “begin Phase 01” text |

**Issues and limitations:** “Windows PowerShell” remains in the setup guide only as a note that Git commands may run from either Windows or WSL; it is not an activation instruction.

**Git activity:** None.

**Tracking changes:** REV-03 resolved; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** REV-04 foundation-test coverage.

### U-0013 — REV-04 foundation-test coverage strengthened

**Date/time:** 2026-12-08 18:34 +07:00  
**Scope:** P01.8 / REV-04  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Expanded `tests/test_foundation.py` to cover the exact CPython 3.12.9 requirement, exact five-file dataset enumeration, live Parquet schema claims for every file (including tags and large-string differences), manifest consistency, full SHA-256, `data.zip` absence, `pip check`, cross-config validation and Git ignore behavior without a silent skip.

| Change type | File | Description |
|---|---|---|
| Modified | `tests/test_foundation.py` | Added exact interpreter, five-file inventory, live schema, archive-absence, `pip check`, Git availability/ignore and cross-config tests; removed the Git skip |
| Modified | `Tracking.md` | REV-04 recorded resolved; test evidence updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| Full foundation suite | `pytest -q -p no:cacheprovider` → **31 passed in 31.72s**, 0 failed, 0 skipped |
| Exact interpreter | `sys.version_info[:3] == (3, 12, 9)` and `platform.python_version() == "3.12.9"` |
| Dataset inventory | Exactly the five authorized filenames in `data/raw` |
| Live schemas | All five files: 30 fields; 2022–2025 `tags` null/INT32/Null; 2026 `tags` list<string>; 2026 `recording_mbid`/`spotify_reference` large_string |
| Archive | `data.zip` absent at project root and under `data/`; manifest says not required/checked |
| Dependency check | `python -m pip check` → `No broken requirements found.` |
| Git | Git availability asserted; raw Parquet untracked; `.venv`, raw data, `data.zip` and artifacts ignored |
| SHA-256 | Full-file hashes recomputed and matched for all five files |

**Issues and limitations:** The suite now requires the verified WSL CPython 3.12.9 environment; it will correctly fail on a different interpreter or missing Git. Runtime increased because the full hashes and live schema checks are intentional.

**Git activity:** None.

**Tracking changes:** REV-04 resolved; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** REV-05 manifest provenance.

### U-0014 — REV-05 manifest provenance clarified

**Date/time:** 2026-12-08 18:36 +07:00  
**Scope:** P01.5 / REV-05  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Clarified that the current `reports/dataset_manifest.json` was generated in the verified WSL2 environment. The original U-0006 Windows generation record remains unchanged as history; this entry corrects the provenance without rewriting it.

| Change type | File | Description |
|---|---|---|
| Modified | `UPDATE.md` | Appended this provenance correction and updated the latest-status summary |
| Modified | `Tracking.md` | REV-05 recorded resolved |

**Verification:**

| Manifest field | Actual value |
|---|---|
| `generated_at_utc` | `2026-12-06T12:33:25.115160+00:00` |
| `tool_versions.python` | `3.12.9` |
| `tool_versions.pyarrow` | `26.0.1` |
| `tool_versions.platform` | `Linux-6.6.114.1-microsoft-standard-WSL2-x86_64-with-glibc2.43` |
| Generation command | `.venv/bin/python scripts/generate_manifest.py` from the repository root in WSL |
| `all_checks_passed` | `true` |

**Issues and limitations:** The earlier Windows-generated manifest recorded in U-0006 is superseded by the current WSL2 artifact. The current manifest is the one verified by the Phase 01 tests and SHA-256 checks.

**Git activity:** None.

**Tracking changes:** REV-05 resolved; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** REV-06 privacy hygiene.

### U-0015 — REV-06 report privacy hygiene

**Date/time:** 2026-12-08 18:39 +07:00  
**Scope:** P01.7 / REV-06  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Redacted host-specific project paths, the local account-bearing Python path and the account-bearing remote URL from the Phase 01 reports. Replaced fixed test paths with portable placeholders, corrected the completion report’s broad privacy claim and added a regression test that scans all report Markdown for host/account patterns.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_environment.md` | Project/git roots and interpreter path redacted; remote URL redacted |
| Modified | `reports/phase01_dependencies.md` | Host paths redacted in the historical section and WSL note |
| Modified | `reports/phase01_completion_report.md` | Portable test path; privacy claim corrected |
| Modified | `tests/test_foundation.py` | Added report host-path/account regression test |
| Modified | `Tracking.md` | REV-06 recorded resolved |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| Host/account grep over `reports/*.md` | No matches for Windows user paths, project absolute paths, WSL mount paths, home paths or account-bearing GitHub URLs |
| Privacy regression test | Passes |
| Full foundation suite | **32 passed in 30.68s**, 0 failed, 0 skipped |
| Raw listener data | No usernames, raw histories or event values in reports; manifest remains metadata/hashes only |

**Issues and limitations:** Historical UPDATE entries may retain host environment metadata for audit history; the append-only log should be treated as private until reviewed for publication. No raw listener identity was found or exposed.

**Git activity:** None.

**Tracking changes:** REV-06 resolved; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** REV-07 genre cross-configuration.

### U-0016 — REV-07 genre cross-configuration resolved

**Date/time:** 2026-12-08 18:42 +07:00  
**Scope:** P01.6 / P01.4 / REV-07  
**Author:** Coding agent  
**Status:** VERIFIED — review finding resolved

**Summary:** Verified `genre` directly in all five authorized Parquet schemas as a nullable `large_string` field. It is an available dataset feature, so it is mapped explicitly as `genre: genre` in `configs/data.yaml`; no external metadata was invented. `src/config.py` now requires every `models.content.text_fields` entry to be mapped in `data.columns`, with positive and negative tests.

| Change type | File | Description |
|---|---|---|
| Modified | `configs/data.yaml` | Added `genre: genre`; documented `columns` as a selected subset |
| Modified | `configs/models.yaml` | Documented that `genre` is dataset-derived and content fields must be mapped |
| Modified | `src/config.py` | Enforced content-field mapping through cross-config validation |
| Modified | `tests/test_foundation.py` | Positive mapping assertions and negative unmapped-field test; live schema asserts `genre` type |
| Modified | `Tracking.md` | REV-07 recorded resolved |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| Live schema, all five files | `genre` is `large_string`, nullable |
| Config load | `genre: genre` present; all content fields mapped |
| Negative cross-config test | Unmapped field rejected with `ConfigError` |
| Full foundation suite | **32 passed in 31.10s**, 0 failed, 0 skipped |

**Issues and limitations:** `data.columns` is a selected feature/audit subset, not all 30 fields; this is documented in the YAML. Genre/tag coverage and value quality remain Phase 02 audit work.

**Git activity:** None.

**Tracking changes:** REV-07 resolved; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation within the authorized Phase 01.

**Next action:** Refresh the Phase 01 completion report and request the second independent audit.

### U-0017 — Phase 01 remediation final verification and second audit request

**Date/time:** 2026-12-08 18:43 +07:00  
**Scope:** P01.1–P01.9 / REV-01–REV-07 final verification  
**Author:** Coding agent  
**Status:** VERIFIED — remediation complete; second independent audit requested

**Summary:** All seven review findings are resolved and the Phase 01 completion report has been refreshed. The final verification run passed the full foundation suite, `pip check`, all five manifest hashes, leakage-policy rejection, documentation consistency and report-privacy checks. Phase 01 remains IN_REVIEW at 9/9 tasks with 0/7 phases approved; Phase 02 remains LOCKED. A second independent read-only audit is requested; the owner decision is still pending.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_completion_report.md` | Remediation evidence, 32-test results, enforced leakage policy, `genre` mapping and updated limitations |
| Modified | `Tracking.md` | Test evidence, dashboard, current state and session handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification (final run):**

| Check | Actual result |
|---|---|
| Full foundation suite | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` → **32 passed in 32.82s**, 0 failed, 0 skipped |
| Dependency consistency | `.venv/bin/python -m pip check` → `No broken requirements found.` |
| SHA-256, all five files | All five values match `reports/dataset_manifest.json`; byte sizes and row counts unchanged |
| Raw-file inventory | Exactly five authorized Parquet files in `data/raw` |
| Archive policy | `data.zip` absent at project root and under `data/`; not required by the manifest |
| Leakage policy | Negative tests reject random split, missing/false timestamp grouping and non-frozen test scoring |
| Cross-config | All content fields mapped; negative test rejects an unmapped field |
| Report privacy | No host-specific paths, local account names or account-bearing remote URLs in `reports/*.md` |
| Git | No commit, push, reset or GC; Phase 01 files remain uncommitted for owner review |

**Issues and limitations:** No open P0/P1 issues. R-002 (schema/value audit), R-003 (provenance/licensing) and R-004 (cardinality/resources) remain planned Phase 02 investigations. The project ledgers may retain historical environment metadata and should be treated as private until reviewed for publication.

**Git activity:** None.

**Tracking changes:** REV-01–REV-07 resolved; progress remains 9/55 verified; P01 9/9 IN_REVIEW; 0/7 phases approved; Phase 02 LOCKED.

**Owner approval:** Not requested and not implied; a second independent read-only audit is requested first.

**Next action:** Second independent `@reviewer` audit of the remediated Phase 01 evidence. After its report, stop for explicit owner approval or change request.

### U-0018 — second independent audit recorded; two P3 privacy residuals open

**Date/time:** 2026-12-08 18:58 +07:00  
**Scope:** P01.1–P01.9 / second independent audit  
**Author:** Coding agent; audit by independent reviewer  
**Status:** IN_REVIEW — audit complete, owner decision pending

**Summary:** The second independent read-only audit returned **PASS WITH WARNINGS** with no P0/P1 findings. It confirmed REV-01–REV-05 and REV-07 as resolved and REV-06 as substantially resolved, but identified two P3 privacy-hygiene residuals. No code changed after the audit; the completion report and ledgers now record the verdict and open residuals. Phase 01 remains IN_REVIEW at 9/9 tasks (9/55 project-wide), 0/7 phases approved, and Phase 02 remains LOCKED.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_completion_report.md` | Status and executive summary updated with the second-audit verdict; REV2-01/REV2-02 recorded in issues and owner decision |
| Modified | `README.md` | Project status and next action reconciled with the second-audit verdict and owner decision |
| Modified | `Tracking.md` | Fix-first queue, current state, active task and handoff updated with the audit result |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Audit findings:**

| Priority | Issue ID | Evidence | Defect / impact | Recommended fix |
|---|---|---|---|---|
| 🟡 P3 | REV2-01 | `reports/phase01_dependencies.md`; `reports/phase01_completion_report.md`; `tests/test_foundation.py` privacy regex | A bare WSL drive-mount path remains in two reports; the regex only catches the form with a trailing slash. Minor host-environment disclosure; no account or listener data. | Replace with generic wording; extend the regex; rerun privacy/full tests; append a correction. |
| 🟡 P3 | REV2-02 | `UPDATE.md` historical entry (U-0003) | The append-only ledger retains a local account-bearing Python executable path. Phase 01 reports are clean; the ledger should remain private until sanitized. | Redact with a logged correction or record explicit owner deferral; optionally add a ledger privacy check. |

**Verification:**

| Check | Actual result |
|---|---|
| Second reviewer verdict | **PASS WITH WARNINGS**; no P0/P1; REV-01–REV-05 and REV-07 PASS; REV-06 WARNING due to REV2-01/REV2-02 |
| Reviewer execution | Reviewer did not execute tests or commands; verdict is based on static inspection of code, evidence and recorded results |
| Final foundation suite (recorded) | **32 passed in 32.82s**, 0 failed, 0 skipped |
| Targeted documentation/privacy tests after ledger updates | **2 passed in 1.81s** (`reports_do_not_expose` and `setup_documentation` selections) |
| Dependency consistency (recorded) | `python -m pip check` → `No broken requirements found.` |
| SHA-256 (recorded) | All five values match `reports/dataset_manifest.json` |
| Phase state | 9/55 tasks verified; P01 9/9 IN_REVIEW; 0/7 phases approved; Phase 02 LOCKED |

**Issues and limitations:** REV2-01 and REV2-02 are P3, non-blocking residuals. REV2-02 needs an owner decision because `UPDATE.md` is append-only; redacting the historical account path requires a logged correction. No raw data, models, evaluation outputs or Phase 02 artifacts were touched.

**Git activity:** None.

**Tracking changes:** Second audit recorded; REV2-01/REV2-02 opened as P3 owner decisions; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested and not implied; owner decision on Phase 01 and the two P3 residuals is pending.

**Next action:** Owner reviews the audit result and completion report, then approves Phase 01, requests changes, or explicitly defers the P3 residuals. Do not start Phase 02.

### U-0019 — REV2-01/REV2-02 privacy remediation

**Date/time:** 2026-12-08 19:12 +07:00  
**Scope:** P01.7 / REV2-01, REV2-02  
**Author:** Coding agent  
**Status:** VERIFIED — authorized privacy remediation complete; third audit pending

**Summary:** The owner authorized remediation of REV2-01 and REV2-02 only. Replaced the two machine-specific WSL drive-mount references in the Phase 01 reports with portable wording, strengthened the privacy test to detect Windows, WSL and Linux account paths in reports and account-bearing paths in the ledgers, and redacted the account-bearing Python executable path in historical U-0003 under a narrowly authorized exception to the append-only policy. The original event, technical meaning and date of U-0003 are preserved; only the path was replaced with `<host-python-3.12>`. No other historical entry was rewritten or deleted.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_dependencies.md` | WSL drive-mount wording replaced with portable host-mount wording |
| Modified | `reports/phase01_completion_report.md` | WSL mount path replaced; REV2-01/REV2-02 recorded as resolved |
| Modified | `tests/test_foundation.py` | Privacy test covers Windows absolute paths, bare WSL mounts, Linux account paths and account-bearing ledger paths |
| Modified | `UPDATE.md` | U-0003 account-bearing Python path replaced with `<host-python-3.12>`; this entry and latest-status summary |
| Modified | `README.md` | Status and next action reconciled with the privacy remediation |
| Modified | `Tracking.md` | REV2-01/REV2-02 marked resolved; current state and handoff updated |

**Git safety (checked before editing):**

| Check | Actual result |
|---|---|
| `UPDATE.md` tracked | Yes |
| Phase 01 reports tracked | No — all three are untracked |
| Report history | No reachable commits |
| Sensitive path in reachable Git history | **No** — checked all 73 reachable commits with `git grep` and `git log -S`; the path exists only in the uncommitted working tree |
| Commit / push / amend / reset / GC | None |
| Git history rewrite | None |

**Verification:**

| Check | Actual result |
|---|---|
| Report path scan | No Windows absolute paths, bare WSL mounts or Linux account paths in `reports/*.md` |
| Ledger account scan | No Windows absolute paths, Linux account paths or account-bearing GitHub URLs in `UPDATE.md`, `Tracking.md` or `README.md` |
| U-0003 context | Date, scope, verification meaning and historical event preserved; only the path placeholder changed |
| Other history entries | Unchanged; U-0007 retains a non-account WSL mount reference as required by the owner's instruction |
| Privacy test | Strengthened; full-suite rerun recorded in U-0020 |

**Issues and limitations:** The non-account WSL mount note in historical U-0007 was intentionally not rewritten because the owner authorized redaction of U-0003 only and prohibited rewriting other entries. No raw data, models or Phase 02 artifacts were touched.

**Git activity:** None. Working-tree edits only.

**Tracking changes:** REV2-01/REV2-02 resolved; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested; remediation was explicitly authorized. Phase 01 is not approved.

**Next action:** Run final verification and append U-0020; then request the third independent read-only audit.

### U-0020 — Final privacy remediation verification

**Date/time:** 2026-12-08 19:25 +07:00  
**Scope:** P01.1–P01.9 / final verification for REV2-01 and REV2-02  
**Author:** Coding agent  
**Status:** VERIFIED — third independent audit requested

**Summary:** Final verification after the authorized privacy remediation passed. The full foundation suite, `pip check`, all five manifest hashes, the strengthened privacy scan, and README/Tracking/UPDATE consistency checks are green. The completion report and ledgers now record the remediation; a third independent read-only audit is requested. Phase 01 remains IN_REVIEW at 9/9 tasks (9/55 project-wide), 0/7 phases approved, and Phase 02 remains LOCKED.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_completion_report.md` | Final 31.13s test result, privacy remediation evidence and third-audit status |
| Modified | `Tracking.md` | Final test evidence, resolved REV2-01/REV2-02, dashboard and handoff |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| Full foundation suite | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` → **32 passed in 31.13s**, 0 failed, 0 skipped |
| Targeted privacy/docs rerun after ledger edits | **2 passed in 1.87s** (`reports_do_not_expose` and `setup_documentation` selections) |
| Dependency consistency | `.venv/bin/python -m pip check` → `No broken requirements found.` |
| SHA-256, 2022 file | Matches manifest: `31dac565...1dbc522` |
| SHA-256, 2023 file | Matches manifest: `82ced82c...237a242` |
| SHA-256, 2024 file | Matches manifest: `3ca92ce7...0de8325` |
| SHA-256, 2025 file | Matches manifest: `1ccceb8f...914d36d` |
| SHA-256, 2026 file | Matches manifest: `0dbf3fc3...58a52304` |
| Privacy scan | No Windows absolute paths, bare WSL mounts or Linux account paths in `reports/*.md`; no account-bearing paths or GitHub account URLs in `UPDATE.md`, `Tracking.md` or `README.md` |
| U-0003 redaction | Path replaced with `<host-python-3.12>`; event, date and technical meaning preserved; no other history entry rewritten |
| Git safety | No commit, push, amend, reset or GC; no Git history rewrite; reports remain untracked and all Phase 01 files remain uncommitted |
| Documentation consistency | README, Tracking, UPDATE latest status and completion report all state third audit requested, 9/55, P01 9/9 IN_REVIEW, 0/7 phases approved, Phase 02 LOCKED |

**Issues and limitations:** Historical U-0007 retains a non-account WSL mount reference as required by the owner's instruction not to rewrite other entries. REV2-01 and REV2-02 are resolved; no open P0/P1 issues remain. R-002–R-004 remain planned Phase 02 investigations.

**Git activity:** None. Working-tree edits only.

**Tracking changes:** REV2-01/REV2-02 resolved; progress remains 9/55; P01 9/9 IN_REVIEW; 0/7 phases approved; Phase 02 LOCKED.

**Owner approval:** Not requested and not implied; third audit first, then owner decision.

**Next action:** Third independent read-only `@reviewer` audit covering both privacy findings and the complete Phase 01 acceptance criteria. After its report, stop for owner approval.

### U-0021 — third independent audit recorded; REV3-01/REV3-02 await owner authorization

**Date/time:** 2026-12-09 07:33 +07:00  
**Scope:** P01.1–P01.9 / third independent audit  
**Author:** Coding agent; audit by independent reviewer  
**Status:** IN_REVIEW — audit complete, owner decision pending

**Summary:** The third independent read-only audit returned **PASS WITH WARNINGS** with no P0/P1 findings. It confirmed REV2-01 and REV2-02 as resolved and accepted the Phase 01 evidence, but identified two new P3 residuals: machine-specific mount references remain in `docs/environment_setup.md` and are outside the privacy scan (REV3-01), and the privacy regex misses inline-code Linux account paths and WSL-mounted account paths in ledgers (REV3-02). The owner authorized only REV2-01/REV2-02, so no remediation of REV3-01/REV3-02 was performed. The Build Agent rechecked the Git-history claim: 73 reachable commits searched, no match, and no match in the current working diff.

| Change type | File | Description |
|---|---|---|
| Modified | `reports/phase01_completion_report.md` | Third-audit verdict and REV3-01/REV3-02 open P3 rows added |
| Modified | `Tracking.md` | Third-audit result, open P3 rows, current state and handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Third-audit findings:**

| Priority | Issue ID | Evidence | Defect / impact | Recommended fix |
|---|---|---|---|---|
| 🟡 P3 | REV3-01 | `docs/environment_setup.md`; privacy test scope | Machine-specific mount references and a bare Windows drive remain in a P01.7 setup deliverable; docs are outside the privacy scan. Minor host-environment disclosure; no account or listener data. | Replace with portable wording; add `docs/*.md` to the privacy scan; rerun docs/privacy checks. Owner authorization required. |
| 🟡 P3 | REV3-02 | `tests/test_foundation.py` privacy patterns | Regex false negatives: inline-code Linux account paths and WSL-mounted account paths in ledgers are not detected. No current leak found, but recurrence could be missed. | Broaden the patterns, add synthetic positive cases and preserve the U-0007 non-account exception. Owner authorization required. |

**Verification:**

| Check | Actual result |
|---|---|
| Third reviewer verdict | **PASS WITH WARNINGS**; no P0/P1; REV2-01 and REV2-02 PASS; REV3-01/REV3-02 new P3 |
| Reviewer execution | Reviewer did not execute tests or commands; verdict is based on static inspection of code, evidence and recorded results |
| Full foundation suite (recorded) | **32 passed in 31.13s**, 0 failed, 0 skipped |
| Targeted privacy/docs rerun (recorded) | **2 passed in 1.87s** |
| Dependency consistency (recorded) | `python -m pip check` → `No broken requirements found.` |
| SHA-256 (recorded) | All five values match `reports/dataset_manifest.json` |
| Git history recheck | 73 reachable commits searched with `git grep`; no match for the redacted account path; no match in the current working diff; no commit/push/amend/reset/GC |
| Phase state | 9/55 tasks verified; P01 9/9 IN_REVIEW; 0/7 phases approved; Phase 02 LOCKED |

**Issues and limitations:** REV3-01 and REV3-02 are P3, non-blocking residuals requiring explicit owner authorization. No code or documentation changes were made after the third audit other than recording its result. R-002–R-004 remain planned Phase 02 investigations.

**Git activity:** None. Working-tree edits only.

**Tracking changes:** Third audit recorded; REV3-01/REV3-02 opened as P3 owner decisions; progress remains 9/55; Phase 01 stays IN_REVIEW.

**Owner approval:** Not requested and not implied; the third audit report is returned for owner decision.

**Next action:** Owner decides whether to authorize REV3-01/REV3-02 remediation or accept/defer them, and whether to approve Phase 01. Do not start Phase 02.

### U-0022 — Phase 01 approved; Phase 02 authorized

**Date/time:** 2026-12-09 07:40 +07:00  
**Scope:** P01 / APPROVAL; P02 / AUTHORIZATION  
**Author:** Owner decision recorded by coding agent  
**Status:** APPROVAL — Phase 01 approved; Phase 02 in progress

**Summary:** The owner approved Phase 01 and explicitly deferred REV3-01 and REV3-02 as non-blocking P3 issues to resolve before public release. The owner authorized Phase 02 — Dataset investigation and EDA — using the existing WSL CPython 3.12.9 environment and the currently selected free model. Work starts at P02.1 and continues in dependency order, preserving the raw dataset, updating project documents after each task, and stopping at the Phase 02 approval gate. No commit, push or Phase 03 work is authorized.

| Change type | File | Description |
|---|---|---|
| Modified | `Tracking.md` | Phase 01 marked APPROVED; Phase 02 IN_PROGRESS; P02.1 IN_PROGRESS; REV3-01/REV3-02 deferred; owner ledger and handoff updated |
| Modified | `UPDATE.md` | This approval entry and latest-status summary |

**Owner decision record:**

| Item | Decision |
|---|---|
| Phase 01 | 🟢 Approved |
| REV3-01 / REV3-02 | 🟡 Deferred as non-blocking P3; resolve before public release |
| Phase 02 | 🔵 Authorized; start P02.1 in dependency order |
| Environment | Existing WSL CPython 3.12.9 `.venv` |
| Model | Currently selected free OpenCode model |
| Stop condition | Phase 02 approval gate |
| Git / next phase | No commit, push or Phase 03 without explicit owner approval |

**Verification:**

| Check | Actual result |
|---|---|
| Phase progress | 1/7 phases approved |
| Phase 01 tasks | 9/9 verified and approved |
| Phase 02 tasks | 0/9 verified; P02.1 IN_PROGRESS |
| Project task progress | 9/55 verified |
| Phase 03 | LOCKED |

**Issues and limitations:** REV3-01/REV3-02 remain open as deferred P3 items in `Tracking.md` and must be resolved before public release. Raw data remains read-only.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P01 APPROVED; P02 IN_PROGRESS; P02.1 IN_PROGRESS; owner approval ledger updated.

**Owner approval:** Explicitly granted 2026-12-09 for Phase 01 and Phase 02 authorization.

**Next action:** P02.1 — design the audit, implement the bounded Parquet reader, audit configuration and fixture tests.

### U-0023 — P02.1 audit design, bounded reader and fixture tests verified

**Date/time:** 2026-12-09 08:03 +07:00  
**Scope:** P02.1  
**Author:** Coding agent  
**Status:** VERIFIED — P02.1 complete; P02.2 next

**Summary:** Implemented the Phase 02 audit design and bounded Parquet reader. The reader projects an explicit column list, reads 100,000-row batches with deterministic single-threaded I/O, validates projections and row groups, reads exact footer row counts, and fails fast when the projected batch estimate exceeds the 256 MiB budget. `configs/data.yaml` now records the audit projection, exact/approximate distinct-count policy and resource budget; `src/config.py` validates the new contract. The design is documented in `docs/phase02_audit_design.md` and covered by 25 synthetic fixture tests. No raw data was modified.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/load.py` | Bounded reader, footer metadata, audit settings, count policy and memory-budget guard |
| Added | `tests/test_data_load.py` | 25 fixture tests for batching, projection, row groups, metadata, budget, count policy and config validation |
| Added | `docs/phase02_audit_design.md` | Batch, projection, count, resource and evidence design |
| Modified | `configs/data.yaml` | `audit` section: 100,000-row batches, 10 projected columns, auto count policy, 256 MiB budget |
| Modified | `src/config.py` | Validation for the audit projection, count policy and resource budget |
| Modified | `README.md` | Status and next action moved to P02.2 |
| Modified | `Tracking.md` | P02.1 verified; progress 10/55; P02 1/9; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | **25 passed in 5.90s**, 0 failed, 0 skipped |
| Full suite | **57 passed in 29.36s**, 0 failed, 0 skipped |
| Dependency consistency | `python -m pip check` → `No broken requirements found.` |
| Real-file smoke | Five files read with the configured projection; 30 fields per file; footer rows 1,060,932 / 1,260,390 / 1,461,927 / 1,500,880 / 2,810,946; total **8,095,075** |
| Batch shape | 100,000 rows on the first batch of every file; 10 projected columns; row groups 2/2/2/2/3 |
| Count policy | 2022–2025 → exact (≤ 2,000,000 rows); 2026 → approximate (2,810,946 rows) |
| Memory estimate | Pre-flight 39.9 MiB (2022–2025) and 88.7 MiB (2026) per batch, below the 256 MiB budget; measured first-batch `nbytes` 14.9–15.5 MiB |
| Raw-data safety | Read-only access; no raw file, manifest or checksum was modified |

**Issues and limitations:** The approximate distinct-count estimator itself is scheduled for P02.4; P02.1 records the policy and sampling contract. The 2022–2025 `tags` Arrow type is still `null` at metadata level and 2026 is `list<string>`; actual values are audited in P02.2. Batch memory figures are pre-flight estimates plus a first-batch measurement, not a full-scan maximum.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.1 VERIFIED; tasks 10/55; P02 1/9; active task P02.2; test execution 57 passed.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9.

**Next action:** P02.2 — scan every source file, reconcile rows, inspect Arrow types and actual `tags` values by year.

### U-0024 — P02.2 source-file and `tags` profile verified

**Date/time:** 2026-12-09 08:15 +07:00  
**Scope:** P02.2  
**Author:** Coding agent  
**Status:** VERIFIED — P02.2 complete; P02.3 next

**Summary:** Scanned all five authorized Parquet files with bounded batches, reconciled footer rows, row-group sums and scanned `tags` rows, and profiled actual `tags` values by year. All five files reconcile to **8,095,075** rows. The 2022–2025 `tags` columns are null-only at the logical level (physical INT32 with logical type `Null`); 2026 is `list<string>` with 2,806,276 null rows, 4,670 non-empty rows, 6,798 elements, 581 distinct tags, zero empty lists and zero null elements. Schema differences are `recording_mbid` and `spotify_reference` (`string` → `large_string`) and `tags` (`null` → `list<string>`). The proposed common representation widens the string columns losslessly and preserves `null` versus `[]` for tags; no lossy cast is proposed. Aggregate JSON/Markdown evidence was generated. No raw data was modified.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/audit.py` | Footer/statistics profiling, exact `tags` scan, schema differences and common representation |
| Added | `scripts/audit_dataset.py` | Reproducible P02.2 profile generator with atomic report writes |
| Added | `tests/test_data_audit.py` | 6 fixture tests for tags, null-only columns, reconciliation, schema differences and report output |
| Added | `reports/phase02_file_profile.json` | Full aggregate per-file profile |
| Added | `reports/phase02_file_profile.md` | Human-readable profile, reconciliation, schema and null tables |
| Modified | `docs/phase02_audit_design.md` | P02.2 status and measured scan cost |
| Modified | `README.md` | Status and next action moved to P02.3 |
| Modified | `Tracking.md` | P02.2 verified; progress 11/55; P02 2/9; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Key findings:**

| Finding | Evidence |
|---|---|
| Row reconciliation | Every file: footer rows = row-group sum = scanned tags rows; total 8,095,075 |
| 2022–2025 `tags` | 100% null in each file; physical INT32, logical type `Null`; no readable tag values |
| 2026 `tags` | 2,806,276 null, 4,670 non-empty, 0 empty lists, 6,798 elements, 581 distinct, 0 null elements |
| Schema differences | `recording_mbid` and `spotify_reference`: `string` → `large_string`; `tags`: `null` → `list<string>` |
| Common representation | `tags` nullable `list<string>` preserving null versus empty; no lossy cast |
| Null coverage | `genre` 100% null in 2022–2025 and 99.98% in 2026; `recording_mbid` 98.96–99.49% null in 2022–2025 and 93.15% in 2026; `played_ms` 98.33–100% null; `duration_ms` 54.61–72.69% null |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | **6 passed in 5.94s**, 0 failed, 0 skipped |
| Full suite | **63 passed in 28.94s**, 0 failed, 0 skipped |
| Dependency consistency | `python -m pip check` → `No broken requirements found.` |
| Full P02.2 scan | **7.13s**, maximum RSS **125,764 KB** (~123 MiB), well below the ~1 GiB target |
| Row reconciliation | Five files, **8,095,075** rows; all footer, row-group and tags-scan totals match |
| Tags scan | 2022–2025 null-only; 2026 4,670 non-empty rows, 6,798 elements, 581 distinct, 0 empty, 0 null elements |
| Privacy scan | Reports contain no Windows/WSL/Linux account paths or GitHub account URLs; aggregate evidence only |
| Raw-data safety | Read-only access; no raw file, manifest or checksum was modified |

**Issues and limitations:** Row-level null counts for the nested `artist_names` and `artist_mbids` lists are deferred to P02.4/P02.5 because leaf statistics are not row-level. The 2022–2025 `tags` physical INT32 column is logical `Null`; no conforming reader exposes tag values, so the common representation treats those years as null. 2026 tags are sparse (0.17% of rows). No cleaning, identity resolution or splitting was applied.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.2 VERIFIED; tasks 11/55; P02 2/9; active task P02.3; test execution 63 passed.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9.

**Next action:** P02.3 — audit `timestamp`, `timestamp_utc`, time zones, invalid values, year mismatches, actual date ranges and same-time groups.

### U-0025 — P02.3 temporal audit verified

**Date/time:** 2026-12-09 08:35 +07:00  
**Scope:** P02.3  
**Author:** Coding agent  
**Status:** VERIFIED — P02.3 complete; P02.4 next

**Summary:** Audited `timestamp` (Unix seconds), `timestamp_utc` (`timestamp[ms, tz=UTC]`), `timestamp_issue`, actual ranges, same-time groups and provisional group-safe cutoffs across all five files. Every one of the **8,095,075** rows has a non-null, positive timestamp; `timestamp` and `timestamp_utc` agree on every row; there are zero year mismatches and zero `timestamp_issue` flags. The 2022–2025 files cover full calendar years; 2026 runs from 2026-01-01 to 2026-11-30. A major concentration was found: 2026-11-29 alone contains **1,377,522** rows (49.0% of the 2026 file), so the provisional row-based 80/10/10 cutoffs produce a **14.0-hour** test window. This is recorded as risk **R-005** for P02.5/P02.7/P02.8/P03.5; no split is frozen in Phase 02. No raw data was modified.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/temporal.py` | Temporal scan, invalid/mismatch checks, same-time groups, top UTC days, cutoffs and JSON/Markdown writers |
| Added | `scripts/audit_temporal.py` | Reproducible P02.3 profile generator with atomic report writes |
| Added | `tests/test_data_temporal.py` | 6 fixture tests for valid/invalid/mismatched timestamps, UTC type enforcement, group-safe cutoffs, cross-file grouping and report output |
| Added | `reports/phase02_temporal_profile.json` | Full aggregate temporal profile, top days, cutoffs, key findings and checks |
| Added | `reports/phase02_temporal_profile.md` | Human-readable per-file/global summary, key findings, top days and cutoffs |
| Modified | `docs/phase02_audit_design.md` | P02.3 status, measured scan cost and exact-grouping memory note |
| Modified | `README.md` | Status and next action moved to P02.4; R-005 summarized |
| Modified | `Tracking.md` | P02.3 verified; progress 12/55; P02 3/9; R-002 updated; R-005 added; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Key findings:**

| Finding | Evidence |
|---|---|
| Timestamp validity | 8,095,075 rows; 0 null, 0 non-positive, 0 timestamp/UTC mismatches, 0 year mismatches, 0 `timestamp_issue` true |
| Time representation | `timestamp` is integer Unix seconds; `timestamp_utc` is `timestamp[ms, tz=UTC]` in all five files |
| Actual ranges | 2022: 2022-01-01T00:01:23Z–2022-12-31T23:59:59Z; 2023: 2023-01-01T00:00:25Z–2023-12-31T23:59:39Z; 2024: 2024-01-01T00:00:33Z–2024-12-31T23:59:01Z; 2025: 2025-01-01T00:00:25Z–2025-12-31T23:59:53Z; 2026: 2026-01-01T00:00:20Z–2026-11-30T00:55:23Z |
| Same-time groups | 6,486,171 distinct timestamps; 326,437 groups with >1 event; 1,935,341 events in groups; largest group 59 |
| 2026 concentration | 2026-11-29: 1,377,522 rows (49.01% of the 2026 file); next largest 2026-11-28: 47,001 (1.67%) |
| Provisional cutoffs | train 6,476,059 (80.00%) to 2026-10-15T22:31:58Z; validation 809,495 (10.00%) to 2026-11-29T10:55:19Z; test 809,521 (10.00%) 2026-11-29T10:55:20Z–2026-11-30T00:55:23Z |
| Cutoff risk | Row-based 80/10/10 gives a 14.0-hour test window dominated by the 2026-11-29 concentration; R-005 requires investigation before the split is frozen |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | **6 passed in 8.30s**, 0 failed, 0 skipped |
| Full suite | **69 passed in 38.81s**, 0 failed, 0 skipped; post-documentation rerun **69 passed in 42.23s** |
| Dependency consistency | `python -m pip check` → `No broken requirements found.` |
| Full P02.3 scan | **17.42s**, maximum RSS **522,400 KB** (~510 MiB), below the ~1 GiB target; exact global grouping is a separate allocation from the 256 MiB batch budget |
| Timestamp reconciliation | 8,095,075 rows; all valid; 0 nulls, 0 non-positive, 0 UTC mismatches, 0 year mismatches |
| Cutoff reconciliation | Cutoff rows sum to 8,095,075 valid timestamps; all boundaries land between whole timestamp groups |
| Privacy scan | Reports contain no Windows/WSL/Linux account paths or GitHub account URLs; aggregate evidence only |
| Raw-data safety | Read-only access; no raw file, manifest or checksum was modified |

**Issues and limitations:** R-005 is an open P1 investigation risk, not a confirmed data error: the 2026-11-29 concentration may reflect a bulk import, duplicate records or genuine activity and must be investigated in P02.5/P02.7 before P02.8/P03.5 freeze a temporal policy. Candidate cutoffs are provisional and row-based; a time-based or minimum-window alternative must be evaluated. Same-time groups use integer seconds because no sub-second field exists. Top UTC days are capped at five per file in Markdown and ten in JSON; full daily histograms are not stored. R-002 was updated: schema values are audited, and harmonization remains a P03.2 action.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.3 VERIFIED; tasks 12/55; P02 3/9; active task P02.4; test execution 69 passed; R-005 added; R-002 updated; handoff updated.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9.

**Next action:** P02.4 — count users, identifiers, recordings, artists and interactions; investigate null IDs, MBID/MSID conflicts, one-to-many mappings and repeated listens.

### U-0026 — P02.4 identity, conflict and repeated-listen audit verified

**Date/time:** 2026-12-09 18:38 +07:00  
**Scope:** P02.4  
**Author:** Coding agent  
**Status:** VERIFIED — P02.4 complete; P02.5 next

**Summary:** Profiled user, recording and artist identity plus repeated listens across all five files. Every one of the **8,095,075** rows has a usable user, recording and artist identifier, but the identifier population is uneven: `recording_msid` is present on 100% of rows, while `recording_mbid` is present on only **237,011** rows (2.93%). Exact counts are reported for users, MBIDs, artist MBIDs/names and 2022–2025 MSIDs/titles/artists; 2026 high-cardinality fields use the documented deterministic systematic sample and Chao1. The audit also quantified one-to-many MSID/MBID and artist name/MBID mappings and repeated listens. No same-timestamp duplicate groups exist in any file, so repeated listens are genuine different-time events pending the P02.5 duplicate investigation. No raw data was modified.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/identity.py` | Identity, null-ID, conflict, artist-alignment and repeated-listen profiler with JSON/Markdown writers |
| Added | `scripts/audit_identity.py` | Reproducible P02.4 runner with atomic report writes |
| Added | `tests/test_data_identity.py` | 6 fixture tests for null/conflict counting, artist length mismatches, repeated-listens, sampling bounds and report output |
| Modified | `src/data/load.py` | `iter_audit_batches` accepts targeted column projections for P02.4 |
| Modified | `tests/test_data_load.py` | Targeted-projection loader test |
| Added | `reports/phase02_identity_profile.json` | Full aggregate identity/conflict/repeat profile, methods, checks and limitations |
| Added | `reports/phase02_identity_profile.md` | Human-readable identity summary, conflicts, missing IDs, repeats and checks |
| Modified | `docs/phase02_audit_design.md` | P02.4 identity projection and measured scan cost |
| Modified | `README.md` | Status and next action moved to P02.5; P02.4 findings summarized |
| Modified | `Tracking.md` | P02.4 verified; progress 13/55; P02 4/9; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Key findings:**

| Finding | Evidence |
|---|---|
| Users | 28,459 exact distinct `user_id` and 28,459 exact distinct `user_name`; every file has a distinct user count of 107–135 except 2026 (28,458); 2026 contributes 28,351 users not present in 2022–2025 |
| Recording identifiers | `recording_msid` on 8,095,075 rows (100%); `recording_mbid` on 237,011 rows (2.93%); 0 rows without a usable recording ID |
| Recording cardinality | 131,571 exact distinct MBIDs (36,504 artist MBIDs, 95,907 artist names); 1,139,305 exact distinct MSIDs, 703,434 titles and 206,354 artists in 2022–2025 |
| 2026 estimates | Chao1 on a 35.58% systematic sample: 2,204,509 MSIDs, 894,694 titles and 296,113 artists (observed 550,553 / 356,558 / 139,599) |
| Missing identity | 0 rows without user, recording or artist ID; 7,858,064 rows without MBID; 7,478,365 rows without artist names; 7,825,378 without artist MBIDs; 0 rows flagged by `user_id_issue` or `recording_id_issue` |
| User mapping | 28,459 user ID/name pairs; 0 one-to-many mappings — user identity is clean |
| MSID/MBID conflicts | 237,011 rows have both; 155,371 MSIDs and 131,571 MBIDs form 156,117 pairs; 735 MSIDs map to multiple MBIDs (max 3); 15,309 MBIDs map to multiple MSIDs (max 17) |
| Artist conflicts | 143,443 rows have both artist MBID and name; 25,562 MBIDs and 27,321 names form 27,889 pairs; 1,771 MBIDs map to multiple names (max 49); 512 names map to multiple MBIDs (max 18); 2,188 rows have list-length mismatches |
| Repeated listens | 681,477 / 835,326 / 1,017,222 / 1,013,978 repeated events in 2022–2025; 351,125 in the 2026 sample; 0 same-timestamp duplicate groups in every file, so all repeats occur at different timestamps |
| Checks | 8/8 internal checks PASS |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | 6 new tests; identity + loader subset **32 passed in 6.54s**, 0 failed, 0 skipped |
| Full suite | **76 passed in 32.05s**, 0 failed, 0 skipped; post-documentation rerun **76 passed in 30.10s** |
| Dependency consistency | `.venv/bin/python -m pip check` → `No broken requirements found.` |
| Full P02.4 scan | **34.62s**, maximum RSS **810,444 KB** (~792 MiB), below the ~1 GiB audit target |
| Row reconciliation | Footer rows = scanned rows = 8,095,075; all null partitions valid; repeat rows reconcile |
| Privacy scan | `reports/phase02_identity_profile.*` contain no usernames, raw histories, host paths or account URLs; aggregate evidence only |
| Raw-data safety | Read-only access; no raw file, manifest or checksum was modified |

**Data/artifact changes:** Input remains the five authorized Parquet files (8,095,075 rows, 276,198,349 bytes, 30 fields). Reports are aggregate only. Exact global counters hold 28,459 users, 131,571 MBIDs, 36,504 artist MBIDs, 95,907 artist names and the 2022–2025 hash unions for 1,139,305 MSIDs, 703,434 titles and 206,354 artists; 2026 estimates are not added to those exact unions.

**Decisions and deviations:** P02.4 uses exact counts where the row count is at most 2,000,000 (2022–2025) and the documented 1,000,000-row systematic sample plus Chao1 for 2026 high-cardinality fields, consistent with the P02.1 count policy. Cross-year high-cardinality unions and repeated-listen pairs use deterministic 64-bit hashes. Repeated listens are provisionally keyed on `recording_msid`; MBID/MSID resolution is deferred to Phase 03. Empty strings and nulls are excluded from distinct counts and counted as missing usable identifiers.

**Issues and limitations:** 2026 estimates are not unique-event counts and must not be compared with exact 2022–2025 totals. 64-bit hash unions carry a negligible but non-zero collision risk. Artist name/MBID lists are aligned by position; 2,188 length mismatches are counted but not force-aligned. Repeated listens are not all duplicates; the zero same-timestamp groups defer duplicate confirmation to P02.5. R-005 (2026-11-29 concentration) remains an open P1 investigation risk for P02.5/P02.7/P02.8/P03.5.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.4 VERIFIED; tasks 13/55 (24%); P02 4/9; active task P02.5; test execution 76 passed in 32.05s; handoff updated.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9.

**Next action:** P02.5 — investigate duplicate flags, metadata conflicts, duration/played validity, provenance fields and genre/tag coverage by year, including the 2026-11-29 concentration.

### U-0027 — P02.5 quality, duplicate-flag, provenance and coverage audit verified

**Date/time:** 2026-12-09 18:54 +07:00  
**Scope:** P02.5  
**Author:** Coding agent  
**Status:** VERIFIED — P02.5 complete; P02.6 next

**Summary:** Audited the stored duplicate/conflict flags, duration and played-time validity, provenance labels, genre/tag coverage and independent duplicate candidates across all five files. The stored `possible_duplicate_event` flag is **false on every one of the 8,095,075 rows**, so it cannot be used as a duplicate rule. Exact `user_id + recording_msid + timestamp` duplicates are **zero**, matching P02.4, but a normalized `user_id + timestamp + title + artist` key yields **82,148 candidate groups and 83,000 excess events** (max group 4), mostly in 2026. `duration_ms` is null on **63.69%** of rows and `genre` is non-empty on only **623** rows, which limits content-based metadata features. No raw data was modified.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/quality.py` | Flag, duration/played, provenance, genre/tag coverage and duplicate-candidate profiler with JSON/Markdown writers |
| Added | `scripts/audit_quality.py` | Reproducible P02.5 runner with atomic report writes |
| Added | `tests/test_data_quality.py` | 4 fixture tests for flag partitions, duration/played thresholds, coverage, duplicate keys across files, null-typed tags and report output |
| Added | `reports/phase02_quality_profile.json` | Full aggregate quality profile, duplicate candidates, provenance, coverage, checks and limitations |
| Added | `reports/phase02_quality_profile.md` | Human-readable flags, duration/played validity, provenance, coverage, duplicate candidates and checks |
| Modified | `docs/phase02_audit_design.md` | P02.5 targeted projection, measured scan cost and evidence outputs |
| Modified | `README.md` | Status and next action moved to P02.6; P02.5 findings summarized |
| Modified | `Tracking.md` | P02.5 verified; progress 14/55; P02 5/9; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Key findings:**

| Finding | Evidence |
|---|---|
| Stored duplicate flag | `possible_duplicate_event` true on 0 rows; false on all 8,095,075; 0 null |
| Stored conflict flags | `album_conflict` 9 true, `album_conflict_title_mismatch` 4, `music_service_conflict` 6; all in 2026 |
| Exact duplicate candidates | Whole-dataset `user_id+recording_msid+timestamp`: 8,095,075 rows with a key, 8,095,075 distinct keys, 0 groups >1, 0 excess |
| Metadata duplicate candidates | Normalized `user_id+timestamp+title+artist`: 82,148 groups >1 and 83,000 excess events (max group 4); 2026 contributes 80,991 groups and 81,843 excess; 2022–2025 contribute 97 / 772 / 250 / 38 groups, all groups of 2 |
| Duration availability | `duration_ms` null on 5,155,598 rows (63.69%); 0 zero/negative; 3 rows under 1 s; 824 over 1 h; 73 over 6 h; 2 over 24 h; global p50 210,496 ms; max 1,730,455,161 ms (~20.0 days) |
| Played availability | `played_ms` present on 89,402 rows (1.10%); 2022 has none; 11,518 exceed `duration_ms`, 534 exceed 1.5x, 454 exceed 2x and 252 exceed 10x; 2 exceed 24 h; max 148,261,322 ms (~41.2 h) |
| Provenance | `duration_source` 4 labels including the typo `track_metadata.addtional_info.duration_ms` (5 rows); `submission_client` 535 distinct labels, led by `ListenBrainz lastfm importer v2` (4,229,158) and `Spotify Extended Streaming History Importer` (1,818,838); `music_service` 109 distinct labels, led by `spotify` (2,206,471) |
| `spotify_reference` | Non-null on 381,001 rows (4.71%); reported as coverage only because of high cardinality |
| Genre coverage | Non-empty on 623 rows (0.01%), all in 2026; 107 distinct values |
| Tag coverage | Non-empty on 4,670 rows (0.06%), all in 2026; 6,798 elements; 581 distinct values; 2022–2025 `tags` entirely null |
| Checks | 9/9 internal checks PASS |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | **4 passed in 6.71s**, 0 failed, 0 skipped |
| Full suite | **80 passed in 30.49s**, 0 failed, 0 skipped |
| Dependency consistency | `.venv/bin/python -m pip check` → `No broken requirements found.` |
| Full P02.5 scan | **27.81s**, maximum RSS **918,320 KB** (~897 MiB), below the ~1 GiB audit target |
| Row reconciliation | 8,095,075 rows; flag, duration, played, provenance, genre and tag partitions all valid; duplicate-key rows reconcile exactly |
| Privacy scan | `reports/phase02_quality_profile.*` contain no usernames, raw histories, host paths or account URLs; aggregate evidence and metadata labels only |
| Raw-data safety | Read-only access; no raw file, manifest or checksum was modified |

**Data/artifact changes:** Input remains the five authorized Parquet files (8,095,075 rows, 276,198,349 bytes, 30 fields). Reports are aggregate only. Duplicate candidates are exact 64-bit hash groups; no row was removed. The metadata key is a candidate signal, not a confirmed duplicate count.

**Decisions and deviations:** The audit reports the stored duplicate flag as-is and derives independent exact duplicate candidates instead of trusting the flag. Duration/played counts and thresholds are exact; quantiles use a deterministic systematic sample (up to 500,000 rows per file) and are labelled as such. `spotify_reference` is coverage-only to keep memory bounded. `played_ms` is compared with `duration_ms` only where both are present. No cleaning, duplicate removal or split is applied.

**Issues and limitations:** The 82,148 metadata duplicate candidates are not confirmed duplicates: the normalized title/artist key can merge distinct recordings of the same work that share a user and second. 2026 dominates the candidates and must be cross-checked against the 2026-11-29 concentration (R-005) in P02.7 and against the actual cleaning policy in P03.3. Implausible duration/played outliers (for example two durations above 24 h and a 20-day maximum) need an explicit validity rule before feature use. Genre and tag coverage is too sparse for a content model on their own; title/artist features remain the main content signal. R-005 remains open.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.5 VERIFIED; tasks 14/55 (25%); P02 5/9; active task P02.6; test execution 80 passed in 30.49s; handoff updated.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9.

**Next action:** P02.6 — analyze activity, item popularity, long tail, unique user-item pairs and estimated/exact sparsity.

### U-0028 — P02.6 activity, popularity, long-tail and sparsity profile verified

**Date/time:** 2026-12-09 19:13 +07:00  
**Scope:** P02.6  
**Author:** Coding agent  
**Status:** VERIFIED — P02.6 complete; P02.7 next

**Summary:** Profiled activity, item popularity, long-tail concentration, unique user-item pairs and sparsity across all five files. The dataset has **28,459 users**, **2,130,618 distinct MSIDs** and **2,704,231 unique user-item pairs**; global sparsity is **99.9955%** and **5,390,844** rows repeat an existing user-item pair. The top 1% of users account for **84.04%** of events, and the annual cohorts differ sharply: 2022–2025 have only 107–135 users each with a median of 2,299–2,608 distinct items per user, while 2026 has 28,458 users with a median of 20. Almost all earlier users (106/107, 116/117, 124/125, 134/135) also appear in 2026. This cohort skew is recorded as **R-006** and must be investigated in P02.7 and handled explicitly in the split. A dense matrix is infeasible (225.88 GiB), so sparse CSR is required. No raw data was modified.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/activity.py` | User/item/pair unions, count distributions, long-tail, Lorenz, rank-frequency, user-overlap, resource estimates and JSON/Markdown/PNG writers |
| Added | `scripts/audit_activity.py` | Reproducible P02.6 runner with atomic report and figure writes |
| Added | `tests/test_data_activity.py` | 4 fixture tests for counts, sparsity, distributions, unique pairs, missing keys, overlap, rank points and writers |
| Added | `reports/phase02_activity_profile.json` | Full aggregate activity, popularity, overlap, feasibility, checks and limitations |
| Added | `reports/phase02_activity_profile.md` | Human-readable per-file activity, overlap, long-tail, top items, Lorenz, feasibility and checks |
| Added | `reports/phase02_activity_profile.png` | Ranking-frequency and Lorenz figure |
| Modified | `docs/phase02_audit_design.md` | P02.6 fields, method and measured scan cost |
| Modified | `README.md` | Status and next action moved to P02.7; P02.6 findings summarized |
| Modified | `Tracking.md` | P02.6 verified; progress 15/55; P02 6/9; R-006 added; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Key findings:**

| Finding | Evidence |
|---|---|
| Population | 28,459 users, 2,130,618 distinct MSIDs, 2,704,231 unique user-item pairs; 0 rows without a usable user/item key |
| Sparsity | 99.9955% globally; 98.9737% / 99.0507% / 99.1030% / 99.1678% / 99.9956% for 2022–2026 |
| Repeated events | 5,390,844 rows repeat an existing user-item pair; repeated listens are retained, not duplicates |
| User concentration | Events/user median 22, p99 748, max 354,736; top 1% of users 84.04% of events; Gini 0.935; single top user 4.38% |
| Item concentration | Popularity median 1, p99 46, max 5,454; 1,376,421 singletons; top 1% of items 27.18% of events; Gini 0.659 |
| Annual cohort skew | Users 107 / 117 / 125 / 135 / 28,458 for 2022–2026; median items/user 2,515 / 2,579 / 2,299 / 2,608 / 20 |
| User overlap | 2022–2025 users shared with 2026: 106/107, 116/117, 124/125, 134/135; global users 28,459 |
| Feasibility | Dense float32 225.88 GiB; CSR float32 ~20.74 MiB; CSR float64 ~31.06 MiB |
| Checks | 13/13 internal checks PASS |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | **4 passed in 9.20s**, 0 failed, 0 skipped |
| Full suite | **84 passed in 33.49s**, 0 failed, 0 skipped |
| Dependency consistency | `.venv/bin/python -m pip check` → `No broken requirements found.` |
| Full P02.6 scan | **33.62s**, maximum RSS **817,076 KB** (~798 MiB), below the ~1 GiB audit target |
| Row reconciliation | 8,095,075 rows; event counts reconcile to rows minus 0 missing-key rows; pair and distribution checks all pass |
| Privacy scan | `reports/phase02_activity_profile.*` contain no usernames, raw histories, host paths or account URLs; top-item labels are public metadata |
| Raw-data safety | Read-only access; no raw file, manifest or checksum was modified |

**Data/artifact changes:** Input remains the five authorized Parquet files (8,095,075 rows, 30 fields). Reports are aggregate only; the top-item table exposes public recording metadata but no listener identity. User/item/pair counts use exact 64-bit hash unions; collision risk is negligible but not zero. Item identity remains provisional `recording_msid` until P03.4.

**Decisions and deviations:** Unique users, items and pairs are exact via hash unions, not sampled. Global `items_per_user` is reported as an average while the distribution is per file; this is labelled. Sparsity is shown to four decimal places because it is close to 1. User overlap compares exact IDs observed in each file and is not proof of the same person. Dense storage is rejected. No cleaning, duplicate removal or split was applied.

**Issues and limitations:** **R-006** is opened as an open P1 risk: the annual files are not comparable cohorts, and nearly all earlier users also appear in 2026. This affects warm/cold coverage, validation/test representativeness and any claim that the model generalizes to new users. P02.7 must determine whether the files are filtered or sampled cohorts; P02.8/P03.5 must report per-split user/item coverage and avoid a split whose metrics are dominated by a few power users. R-005 (2026-11-29 concentration) remains open. The 84% top-1% user share means aggregate metrics can be dominated by heavy users, so evaluation should include per-user and cold-start diagnostics. Item identity is provisional.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.6 VERIFIED; tasks 15/55 (27%); P02 6/9; active task P02.7; test execution 84 passed in 33.49s; R-006 added; handoff updated.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9.

**Next action:** P02.7 — investigate dataset provenance, sampling/completeness and license/redistribution rights; protect raw usernames and record unknowns.

### U-0029 — P02.7 provenance, sampling and governance review verified

**Date/time:** 2026-12-09 19:25 +07:00  
**Scope:** P02.7  
**Author:** Coding agent  
**Status:** VERIFIED — P02.7 complete; P02.8 next

**Summary:** Reviewed what the local dataset can and cannot prove about provenance, sampling and redistribution. The five files are intact (8,095,075 rows, 276,198,349 bytes, all SHA-256 match), but **no local archive, license, notice, consent record or source URL exists**, and the Parquet footer metadata contains only `ARROW:schema`/`pandas`. The prepared files are not a uniform API export: 2022–2025 have 15/19/21/23 distinct submission clients each versus 534 in 2026, the top clients are `ListenBrainz lastfm importer v2` (4,229,158 rows) and `Spotify Extended Streaming History Importer` (1,818,838), and `spotify_reference` is non-null on 381,001 rows. Source, selection rule, extraction date, consent basis and terms remain **unknowns requiring owner input** (PV-01…PV-06). A new privacy check found 0 long-name and 0 host-path matches across 21 text files and never prints names. No raw data was modified, copied or published.

| Change type | File | Description |
|---|---|---|
| Added | `src/data/privacy.py` | Exact user-name collection (aggregate only), long-name/host-path text scanning and path-safe reporting |
| Added | `scripts/check_report_privacy.py` | Reproducible privacy check with atomic JSON evidence; names never printed |
| Added | `tests/test_data_privacy.py` | 4 fixture tests for name profiling, empty sets, name/host-path detection and clean scans |
| Added | `reports/phase02_provenance.md` | Provenance, completeness, privacy, license, unknowns, risks and reproduction notes |
| Added | `reports/phase02_privacy_check.json` | Aggregate check evidence: 28,459 names, 5,834 checked, 21 files, 0/0 matches |
| Modified | `docs/phase02_audit_design.md` | P02.7 evidence links and privacy method |
| Modified | `README.md` | Status and next action moved to P02.8; provenance/privacy findings summarized |
| Modified | `Tracking.md` | P02.7 verified; progress 16/55; P02 7/9; R-003 updated; R-007 added; handoff updated |
| Modified | `UPDATE.md` | This entry and latest-status summary |

**Key findings:**

| Finding | Evidence |
|---|---|
| Integrity | 5 files, 8,095,075 rows, 276,198,349 bytes; all SHA-256 match the manifest |
| Local provenance | Only `ARROW:schema`/`pandas` footer metadata; no `data.zip`, license, notice or provenance file in tree or Git history |
| Sampling signal | Submission clients 15/19/21/23 for 2022–2025 vs 534 for 2026; top two clients 4,229,158 and 1,818,838 rows |
| Service mix | 109 distinct `music_service` labels; `spotify` largest at 2,206,471 rows; `spotify_reference` non-null 381,001 rows |
| Metadata coverage | Genre non-empty 623 rows; tags non-empty 4,670 rows / 6,798 elements / 581 distinct, all in 2026 |
| Privacy | 28,459 names; 2–41 chars; 5,834 long names (≥12) checked; 0 name matches, 0 host-path matches in 21 files |
| Cohort disclosure risk | 2022–2025 have only 107–135 users each, so even aggregate per-cohort tables may identify individuals (R-007) |
| Checks | 2/2 privacy checks PASS |

**Verification:**

| Check | Actual result |
|---|---|
| New fixture tests | **4 passed in 6.14s**, 0 failed, 0 skipped |
| Full suite | **88 passed in 33.21s** (post-documentation re-run), 0 failed, 0 skipped |
| Dependency consistency | `.venv/bin/python -m pip check` → `No broken requirements found.` |
| Privacy scan | **28,459 names, 5,834 long names, 21 text files, 0 name matches, 0 host-path matches**, 2/2 checks PASS |
| Privacy scan runtime | 5.16s, maximum RSS 122,184 KB |
| Raw-data safety | Read-only access; no raw file, manifest or checksum modified |

**Data/artifact changes:** No raw data changed. The privacy checker projects only `user_name` to build an exact set and writes aggregate counts plus relative file paths; it never emits a name. The provenance report contains source-level counts and public metadata only.

**Decisions and deviations:** The provenance review deliberately did not query external sites to “fill in” a license, because that would not establish the terms of this prepared extract. Long names (≥12 chars) are tested by exact substring; 2–3-character names (254 of 28,459) are excluded to avoid false positives and the limitation is recorded. R-003 remains open pending owner input, and R-007 is opened for small-cohort disclosure risk.

**Issues and limitations:** The local files cannot prove lineage, selection, consent or redistribution rights. The annual files are almost certainly not a representative ListenBrainz sample (R-006), and the 2026 file is partial (ends 2026-11-30). No username or listener history was written to reports, but the scan covers project text outputs only, not external copies or Git objects. Publication and any public demo remain gated on owner-supplied terms.

**Git activity:** None. No commit, push, reset or GC.

**Tracking changes:** P02.7 VERIFIED; tasks 16/55 (29%); P02 7/9; active task P02.8; test execution 88 passed in 33.21s; R-003 updated; R-007 added; handoff updated.

**Owner approval:** Not requested; Phase 02 approval remains pending until P02.9. Owner input on PV-01…PV-06 is required before publication, not before local analysis.

**Next action:** P02.8 — consolidate findings into a cleaning/split proposal, EDA notebook and `reports/dataset_audit.md`.

### U-0030 — P02.8 and P02.9 verified

**Date/time** — 2026-12-09 21:21 +07:00  
**Scope** — P02.8 and P02.9  
**Author** — Coding agent  
**Status** — VERIFIED. Phase in owner review.

Consolidation now requires the configured per-source row baseline, complete file lists, valid row counts and explicit passing checks. The notebook compares the row-based baseline with two 14-calendar-day windows and records cold listener and item coverage.

| Change | Files |
|---|---|
| Hardened report reconciliation | `src/data/consolidation.py`, `scripts/audit_data.py`, `tests/test_data_consolidation.py` |
| Added and executed the EDA notebook | `notebooks/01_dataset_exploration.ipynb` |
| Rebuilt the consolidated evidence | `reports/dataset_audit.md`, four plots under `reports/figures/` |
| Extended and refreshed the privacy check | `scripts/check_report_privacy.py`, `reports/phase02_privacy_check.json` |
| Prepared phase handoff | `reports/phase02_completion_report.md`, `README.md`, `Tracking.md`, `UPDATE.md` |

The first test run flagged two cases where the synthetic temporal fixture placed its checks under the global section. The fixture now matches the production top-level layout. After fixing the fixture, the full suite passed 103 tests. The notebook privacy regression added one test. A subsequent README edit failed the documentation check until it restored the Phase 01 review history and Phase 03 lock wording. The final rerun passed 104 tests in 37.74s with zero failed or skipped. The real audit passed all 42 published checks across 8,095,075 rows. A tampered report failed with exit 1 and preserved the previous output. The notebook executed in 26.8s. The dependency check passed. The notebook privacy scan initially treated escaped newlines as Windows paths. Scanning decoded notebook text resolved the false positives, and a regression test verifies that paths and names in notebook output are still detected. The final scan checked 26 files with zero long-name or host-path matches.

The proposed 14-day test window expands coverage outside November 29 from 6 to 107,558 rows, while reducing validation to 60,025 rows from 170 listeners. R-005/R-006 carry into cleaned-data verification before training. R-003/R-007 remain open for publication. Raw data stayed read-only and the tests checked source checksums. No Git commit, push or reset occurred.

**Owner decision** — Requested for the Phase 02 audit and preprocessing policy. Phase 03 remains locked pending separate authorization.

### U-0031 — Owner approved Phase 02 and authorized Phase 03

**Date** — 2026-12-09 (Asia/Phnom_Penh)  
**Scope** — P02 approval, separate P03 authorization, P03.1 start  

The owner said, “I approve Phase 02 and the proposed preprocessing policy in reports/dataset_audit.md.” The owner separately authorized Phase 03 and directed work to resume at P03.1. P03.5 must stop at the provisional split comparison for owner review. Phase 04 requires separate approval.

Retain genuine repeats, eligible November 29 events and unconfirmed metadata duplicate candidates. Keep row-local IDs separate from learned mappings and prevent future-derived training changes. Preserve private handling, traceable exclusions and row reconciliation. Compare cleaned-data split candidates with warm/cold listeners, items and evaluation support.

The existing WSL interpreter reports Python 3.12.9. Phase 02 checks are carried forward from U-0030. Tracking now records two approved phases and P03.1 in progress.

### U-0032 — P03.1 schema and lineage contract

**Date** — 2026-12-09 (Asia/Phnom_Penh)

**Status** — VERIFIED

Version 1 Arrow schemas, source-row lineage, owner-only storage and atomic immutable runs are implemented in src/preprocessing/contract.py. The policy and config are in docs/phase03_preprocessing_contract.md and configs/preprocessing.yaml.

**Verification** — 4 targeted tests passed in 1.59s, exit 0.

WSL pytest covered lineage and reconciliation, interrupted and immutable publication, and the README approval workflow. The documentation test now checks the stable approval workflow instead of requiring a completed phase to stay locked. No raw data was read for this task.

**Next authorized action** — P03.2 in progress.

### U-0033 — P03.2 staged source validation

**Date** — 2026-12-09 (Asia/Phnom_Penh)

**Status** — VERIFIED

src/preprocessing/clean.py staged 8,095,075 eligible events and zero exclusions across all five sources. It reconciled row counts per file and kept the Parquet output and ledgers in owner-only WSL storage.

**Verification** — 2 targeted tests passed in 5.42s, exit 0.

The staging command exited 0 in 32.58s, peak RSS 425,240 KiB. Source SHA-256, size, row count and schemas matched the authorized manifest. Fixtures exercised recovery of one missing timestamp representation, disagreement quarantine, ordered reasons, UUID normalization, and distinct null and empty tags. No optional numeric values required nullification on the baseline. Metadata candidates and source flags did not cause exclusions.

**Next authorized action** — P03.3 in progress.

### U-0034 — P03.3 exact duplicate adjudication

**Date** — 2026-12-09 (Asia/Phnom_Penh)

**Status** — VERIFIED

src/preprocessing/deduplicate.py found zero exact exclusions and reconciled all 8,095,075 events. It uses exact user, timestamp and direct recording IDs with a stable source-order survivor. Metadata-only matches are retained.

**Verification** — 2 targeted tests passed in 5.71s, exit 0.

The exact duplicate scan exited 0 in 12.41s, peak RSS 328,632 KiB. Fixtures checked cross-file survivor order, retained genuine repeats and conflicting recording IDs, and verified that a metadata-only candidate remains in the retained view. Hashes only select keys for exact comparison. Exclusion ledgers remain in private WSL storage.

**Next authorized action** — P03.4 in progress.

### U-0035 — P03.4 direct recording identity and training-scoped aliases

**Date** — 2026-12-09 (Asia/Phnom_Penh)

**Status** — VERIFIED

src/preprocessing/identity.py indexed 8,095,075 direct recording keys with intact source lineage: 237,011 observed MBIDs and 7,858,064 MSID fallbacks. The separate alias fitter accepts evidence strictly before a candidate training boundary and only applies inferred aliases to holdouts lacking a direct MBID.

**Verification** — 2 targeted tests passed in 4.96s, exit 0.

P03-I01 resolved. The first fixture run failed because Arrow requires namespace prefix scalars to match the large-string identifier type. Explicit large-string scalars fixed the join. The successful regression covered future conflicts, boundary equality, ambiguous train mappings and immutable training keys. The real private index run exited 0 in 19.34s, peak RSS 323,544 KiB. Learned lookup tables are computed independently per candidate and are not persisted as a final mapping.

**Next authorized action** — P03.5 in progress.

### U-0036 — P03.5 split comparison delivered for owner review

**Date** — 2026-12-09 (Asia/Phnom_Penh)

**Status** — Provisional comparison verified. Cutoff selection and finalized split outputs await the owner's decision, so P03.5 is not counted as a completed Plan task.

Implemented group-preserving candidate partitioning and training-referenced coverage in src/preprocessing/split.py. scripts/compare_preprocessing.py publishes aggregate reports/phase03_split_comparison.md and its JSON companion. The existing data configuration still has null cutoffs. No finalized train, validation or test files were written.

The comparison command exited 0 in 36.56s, peak RSS 840,236 KiB. All 12 targeted tests passed in 5.78s with zero failures or skips. Checks covered equal timestamp groups, train-only aliases, retained repeat listens, immutability, exclusion ledgers, and evaluation support outside the burst. Each candidate reconciled 8,095,075 retained rows, the source checksums still matched, and the new reports had zero host-path matches. The private run directories are mode 0700.

All 1,377,522 burst-day events were retained. The burst includes 27,900 listeners, compared with 7,194 across the remainder of the same UTC year. The busiest hour has 72,138 events, and the largest same-second group has 50. The broad source categories show composition differences without establishing the cause. The row-based candidate uses the nearest whole timestamp-group boundary, which places 17 more events into validation than the Phase 02 diagnostic, with six non-burst test events and no qualifying catalog positives there. The 14-day candidate has 107,558 non-burst test events, including 31,444 warm-listener catalog-positive events across 145 listeners, and fewer validation positives. Both have severe cold start.

**Owner decision** — Review the alternatives at P03.5. Work stops here pending cutoff direction. Phase 04 remains locked.

### U-0037 — Owner approved the 14-day primary split

**Date** — 2026-12-10 (Asia/Phnom_Penh)

The owner approved the two 14-calendar-day holdouts as the primary policy and authorized completion of P03.5–P03.7. Validation starts inclusively at 2026-11-03T00:00:00Z and test starts inclusively at 2026-11-17T00:00:00Z. The configured cutoffs are in configs/data.yaml.

The cleaned comparison supported 107,558 test events outside November 29, including 31,444 warm-listener catalog positives across 145 listeners, versus six events and zero supported listeners in the row-based alternative. The chosen validation population was only 170 listeners. Severe test cold start remains an evaluation risk. The decision used support and temporal coverage, with frozen test scoring and no use of model performance. All eligible burst events remain in test, and identical timestamps are kept together.

### U-0038 — P03.5 published approved chronological splits

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Published owner-only splits-v1 with 6,549,970 train, 60,025 validation and 1,485,080 test events. The cutoff manifest records the UTC boundaries, per-source counts, configuration hashes and SHA-256 values for the three splits and separate training alias table.

**Verification** — 9 targeted tests passed in 6.91s.

Publication exited 0 in 31.56s, peak RSS 459,436 KiB. Whole-second half-open intervals assign equal timestamps together. Train keys use direct observations. Holdout aliases come from the training interval only. The cutoff loader rejects reversed, non-UTC and sub-second boundaries.

**Next action** — P03.6 independent artifact validation.

### U-0039 — P03.6 validated finalized artifacts and coverage

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

scripts/prepare_data.py and src/preprocessing/validate.py verified all five source SHA-256 values, output hashes, complete non-overlapping lineage, timestamp membership, recording identities and evaluation support. reports/phase03_validation.json and notebooks/02_data_preprocessing.ipynb contain aggregate evidence.

**Verification** — 12 targeted tests passed in 6.83s.

The validation-only command exited 0 in 34.39s, peak RSS 1,188,948 KiB. The saved training split reproduced exactly 25,139 aliases and 233 ambiguous MSIDs. Recomputed cohorts and novelty agreed with the approved comparison. The first notebook test could not bind an IPC socket on the mounted project drive (P03-I02). Running the kernel socket in a WSL temporary directory resolved it. The notebook executed in 9.64s and contains no saved outputs.

**Next action** — P03.7 phase completion report.

### U-0040 — P03.7 phase report and owner review

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase03_completion_report.md documents all seven tasks, frozen cutoffs, versioned private files and SHA-256 values, identity validation and separate burst, non-burst, repeat and novel support.

**Verification** — 12 targeted tests passed in 6.83s.

Phase 03 verification is complete. All 8,095,075 retained rows reconcile, including all 1,377,522 eligible November 29 events. The validation set contains 170 listeners and test cold-start is severe. The source checksums matched, test scoring remains frozen, and row-level outputs remain private. The owner may review the complete evidence at the Phase 03 gate.

**Next action** — owner approval requested.

### U-0041 — Full regression before Phase 03 approval

**Date** — 2026-12-10 (Asia/Phnom_Penh)

Ran the complete pytest suite in the existing WSL CPython 3.12.9 environment using `.venv/bin/python -B -m pytest -p no:cacheprovider -ra`. Pytest 9.2.0 collected 122 tests. All 122 passed, with zero failures, skips or errors. Pytest reported 38.22 seconds and exited 0.

This run adds full-suite evidence to the earlier 12-test targeted run. It reused the verified Phase 03 artifacts, with no dataset regeneration or separate audit. No new P0–P3 regression findings were recorded. Phase 03 remains in owner review and Phase 04 remains locked.

### U-0042 — Owner approved Phase 03 and authorized Phase 04

**Date** — 2026-12-10 (Asia/Phnom_Penh)

The owner officially approved Phase 03, accepted all verified deliverables and the 122 passing tests, and separately authorized Phase 04 in dependency order. P04.1 starts with frozen Phase 03 training data. The approved identity and chronological policies carry forward. Fit transformations on train only, keep sparse artifacts private, preserve warm/cold cohorts and frozen test scoring, and run targeted tests per task and a full suite at the Phase 04 gate.

### U-0043 — P04.1 deterministic training mappings

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Private features-v1/mappings contains fingerprinted forward and inverse indices for 188 listeners and 1,369,130 approved recording keys. The manifest pins the frozen train hash.

**Verification** — 1 targeted test passed in 6.41s.

Build exited 0 in 5.56s, peak RSS 566,080 KiB. All 6,549,970 training events reconciled to Phase 03. Ascending identities give deterministic indices and unseen identities return -1. Plan mapping deliverables are in owner-only WSL storage to protect user IDs.

**Next action** — P04.2 in progress.

### U-0044 — P04.2 sparse play counts

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Private features-v1/interactions/play_counts.npz is a canonical 188 × 1,369,130 CSR matrix with 1,630,714 nonzeros and a sum of 6,549,970 training listens. Sparsity is 99.3665%.

**Verification** — 2 targeted tests passed in 7.28s.

Build exited 0 in 14.72s, peak RSS 555,828 KiB. CSR arrays use 13,046,468 bytes. The aggregate exactly matches the frozen training counts, including repeat plays. Fixture checks cover repeated observations, empty dimensions and rejection of unseen training IDs.

**Next action** — P04.3 in progress.

### U-0045 — P04.3 sparse play and ALS confidence weights

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Private features-v1/weights stores float32 log1p play weights and observed confidence 1 + 40 × log1p(count), with implicit estimator alpha fixed at 1.0. The installed implicit 0.7.3 consumed the saved convention in a synthetic fixed-factor calculation.

**Verification** — 1 targeted test passed in 7.96s (OpenBLAS threading warning).

Build exited 0 in 3.54s, peak RSS 180,256 KiB. Confidence range 28.7259–337.8889, 1,630,714 observed entries. Missing pairs stay sparse with solver baseline confidence 1. No model was fitted. The fixed-factor test will constrain BLAS threads during regression.

**Next action** — P04.4 in progress.

### U-0046 — P04.4 training metadata catalog

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Private features-v1/catalog/items.parquet has 1,369,130 index-aligned recording rows, with latest usable training values and field-level source-file/row/time provenance. Titles and artists cover all items; 1,267,180 items have album, 670 have tags and zero have genre in train.

**Verification** — 2 targeted tests passed in 5.66s.

Build exited 0 in 30.94s, peak RSS 1,252,372 KiB. The source scan reconciled 6,549,970 frozen training events before validation UTC start. Equal-time metadata ties follow stable physical training order. Empty metadata does not overwrite earlier usable evidence.

**Next action** — P04.5 in progress.

### U-0047 — P04.5 bounded training content vectors

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Private features-v1/content stores a reloadable encoder and a 1,369,130 × 50,000 float32 CSR matrix with 20,651,920 nonzeros. All item rows are nonempty. IDF and bucket document-frequency filtering use the training catalog only.

**Verification** — 1 targeted test passed in 15.92s.

Build exited 0 in 71.71s, peak RSS 737,476 KiB and 170,691,884 CSR array bytes. Field-namespaced n-grams and categorical tokens use bounded feature hashing before TF-IDF. This avoids unbounded vocabulary growth and permits hash collisions. The reusable profile function aggregates sparse training history only.

**Next action** — P04.6 in progress.

### U-0048 — P04.6 frozen evaluation inputs

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

Private features-v1/evaluation stores fixed train-history query spans and deduplicated relevance for 170 validation and 28,444 test listeners. All cold listeners and items remain in the contract, including queries with no eligible positive.

**Verification** — 1 targeted test passed in 7.05s.

Build exited 0 in 7.94s, peak RSS 1,064,340 KiB. Classified repeat-only, repeat-allowed and novel support reconcile to the independent Phase 03 evidence for full, burst and outside-burst slices. Preserved 28,268 empty-history test queries and 12,563 test queries with no repeat-allowed catalog positive. Test scoring stays frozen.

**Next action** — P04.7 in progress.

### U-0049 — P04.7 artifact reload and resource benchmark

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase04_feature_statistics.json records artifact sizes, stage elapsed times and peak RSS, verified warm/cold cohorts, and the frozen input and stage fingerprints. notebooks/03_feature_engineering.ipynb displays aggregate evidence.

**Verification** — 2 targeted tests passed in 14.56s.

Artifact reload exited 0 in 8.47s, peak RSS 1,131,132 KiB. Reapplied the encoder to 224 distributed catalog rows and reproduced the saved vectors. The completed stages occupy 318,002,079 file bytes, and peak feature build RSS was 1,252,372 KiB. The notebook executed in 8.82s in WSL with no saved outputs.

**Next action** — P04.8 in progress.

### U-0050 — P04.8 frozen feature bundle and phase review

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase04_completion_report.md records every deliverable, validation checks and risks. The private feature manifest freezes the approved Phase 03 input, configuration and feature artifact fingerprints.

**Verification** — 131 collected, 131 passed, 0 failed, 0 skipped in 39.64s (full WSL regression, exit 0).

The command was .venv/bin/python -B -m pytest -p no:cacheprovider -ra. Scope and checkpoints were verified with existing WSL CPython 3.12.9. The final report links resolved and aggregate evidence contained no host-path matches. The 318,002,079 bytes of private artifacts remain owner-only and test scoring is frozen. No new P0–P3 failures were recorded. The burst, sparse metadata and cold-start risks carry forward.

**Next action** — owner approval requested.

### U-0051 — Owner approved Phase 04 and authorized Phase 05

**Date** — 2026-12-10 (Asia/Phnom_Penh)

The owner accepted all eight Phase 04 deliverables, the frozen feature bundle, saved-artifact validation and 131 passing regression tests. Phase 05 is separately authorized in dependency order. Fit on training only, tune on validation, preserve fixed cohorts and candidate policy, and keep scores for test frozen. Keep row-level data and models in private storage. Phase 06 requires separate authorization.

### U-0052 — P05.1 shared recommendation contract

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

src/models/contracts.py defines full-catalog scores, deterministic top-N ties, candidate filtering, unseen handling and common popularity fallback. Private model artifacts pin the approved feature manifest.

**Verification** — 1 targeted test passed in 1.39s.

The toy fixture exercised a tie crossing K, invalid and repeated explicit indices, exclusions, fallback and unknown -1. Phase 05 feature access is restricted to training artifacts and validation evaluation rows. The fixed configuration selects by validation NDCG@10 under repeat-allowed eligibility.

**Next action** — P05.2 in progress.

### U-0053 — P05.2 validation-only ranking metrics

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

src/evaluation/metrics.py and benchmark.py implement precision, recall, NDCG, MAP and hit rate at K=5, 10 and 20, with catalog coverage, fallback and full-catalog rankings.

**Verification** — 2 targeted tests passed in 7.45s.

Hand-calculated fixtures verified duplicate predictions, empty relevance, zero hits, and shared denominators. Reloaded 170 frozen validation queries including 32 cold listeners. Eligible queries total 148 for repeat-allowed and 123 for novel. Unsupported queries stay visible and are excluded from metric means. The benchmark opens neither frozen test queries nor relevance.

**Next action** — P05.3 in progress.

### U-0054 — P05.3 popularity fit and validation

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase05_popularity_validation.json records the selected settings, all validation trials and private artifact hashes. Selected repeat-allowed NDCG@10 is 0.00787392.

**Verification** — 1 targeted test passed in 7.15s.

Stage exited 0 in 29.54s, peak RSS 318,112 KiB. Distinct-listener popularity won over play-count popularity (0.007874 versus 0.000938 NDCG@10). The stored rank supplies the common cold-start fallback. Notebook 04 displays aggregate evidence.

**Next action** — P05.4 in progress.

### U-0055 — P05.4 content_based fit and validation

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase05_content_based_validation.json records the selected settings, all validation trials and private artifact hashes. Selected repeat-allowed NDCG@10 is 0.03433651.

**Verification** — 1 targeted test passed in 15.01s.

Stage exited 0 in 37.87s, peak RSS 534,364 KiB. Log-play profiles won over binary profiles (0.034337 versus 0.022639 NDCG@10). Sparse item vectors are reused, with one query-sized score vector at a time. Seed-track, unseen listener and missing-vector behavior are covered by the fixture. Notebook 05 displays aggregate evidence.

**Next action** — P05.5 in progress.

### U-0056 — P05.5 item_knn fit and validation

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase05_item_knn_validation.json records the selected settings, all validation trials and private artifact hashes. Selected repeat-allowed NDCG@10 is 0.03516375.

**Verification** — 1 targeted test passed in 7.52s.

Stage exited 0 in 25.99s, peak RSS 311,532 KiB. Exact binary cosine is computed in sparse 128-row blocks over 49,876 items meeting train support >=3, with at least two shared listeners per retained edge and common popularity fill outside the graph. The 20-neighbor variant beat 50 (0.035164 vs 0.030759 NDCG@10). Notebook 06 displays aggregate evidence.

**Next action** — P05.6 in progress.

### U-0057 — P05.6 als fit and validation

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase05_als_validation.json records the selected settings, all validation trials and private artifact hashes. Selected repeat-allowed NDCG@10 is 0.04915671.

**Verification** — 4 targeted tests passed in 9.67s.

Stage exited 0 in 136.71s, peak RSS 711,484 KiB. Five CPU fits tuned factor count, regularization, iterations and confidence scale on validation only. Implicit 0.7.3 matched the Phase 04 confidence contract and estimator alpha stayed 1.0. The fit emitted an OpenBLAS threadpool warning when the native runtime loaded; the CLI now imports the estimator before applying its BLAS limit for subsequent runs. Notebook 07 displays aggregate evidence.

**Next action** — P05.7 in progress.

### U-0058 — P05.7 standalone validation comparison and reload checks

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase05_model_comparison.json records every validation trial, K=5/10/20 metrics, cohort denominators, timing, configuration, resource use and verified artifact hashes.

**Verification** — 2 targeted tests passed in 6.46s.

The full eligible training-catalog rebenchmark exited 0 in 57.92s with peak RSS 518,844 KiB. All four reloaded artifacts reproduced ranking digests, metrics and cohort denominators. The four aggregate notebooks executed in WSL in 44.16s and have no saved outputs.

**Next action** — P05.8 in progress.

### U-0059 — P05.8 standalone model bundle and Phase 05 review

**Date** — 2026-12-10 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase05_completion_report.md contains all eight deliverables, the full-catalog leaderboard, resource measurements and remaining risks. The private models-v1 manifest pins four selected models, upstream features, configuration and validation evidence.

**Verification** — 141 collected, 141 passed, 0 failed, 0 skipped in 44.94s (full WSL regression, exit 0).

Boundary command: .venv/bin/python -B -m pytest -p no:cacheprovider -ra. The Phase 05 report links and aggregate-only path checks passed. ALS led repeat-allowed validation NDCG@10 (0.049157); Item-KNN led novel validation NDCG@10 (0.006068). All evaluation used frozen training history and validation-only relevance. Phase 06 remains locked.

**Next action** — owner approval requested.

### U-0060 — Owner approved and closed Phase 05

**Date** — 2026-12-10 (Asia/Phnom_Penh)

The owner officially approved Phase 05 and accepted all eight tasks based on the completion report, validation evidence, artifact reproduction, and successful regression. Phase 05 is closed. Phase 06 requires separate owner authorization.

The selected popularity, content-based, Item-KNN, and implicit ALS configurations and private artifacts stay frozen under the existing model manifest. Its SHA-256 is `801eef7f0c65c3c9d87d3151409ca4e0d862b3139aff1791bc4f772271275fc8`. The standalone validation baseline is `reports/phase05_model_comparison.json`, SHA-256 `705d3ed04e885f0ea0f7d56dba554f04790b5fbb5004168f7f5fb4d014413dd6`. The closeout verified all four model configurations and payload fingerprints against the manifest, the baseline and policy hashes, the frozen test-scoring setting, and owner-only model directories.

Carry forward R-003, R-005, R-006, and R-007. Preserve warm and cold cohorts, unsupported-query counts, and fallback reporting for both ranking protocols. Model and row-level artifacts remain private. The latest regression result is 141 passed in 44.94s.

### U-0061 — Owner authorized Phase 06 validation and freeze preparation

**Date** — 2026-12-11 (Asia/Phnom_Penh)

The owner authorized Phase 06 and its independent review workflow. P06.1 starts from the approved standalone baseline and frozen feature inputs. Develop and compare weighted and adaptive approaches on validation only. Preserve warm and cold cohorts, unsupported-query and fallback reporting, and November 29 test slices. Test scoring requires separate owner authorization after review of the P06.3 lock, so P06.4–P06.7 await that gate.

### U-0062 — P06.1 bounded hybrid contract

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Status** — VERIFIED

docs/phase06_hybrid_contract.md and src/models/hybrid.py define a bounded source union, min-max and reciprocal-rank normalization, adaptive training-history weights, and shared popularity fallback.

**Verification** — 2 targeted tests passed in 1.62s.

Fixtures checked novelty exclusion before retrieval, tied candidate limits, missing scores, normalization and adaptive weight renormalization. Unknown or empty histories use the approved fallback and no validation or test scores were produced for this task.

**Next action** — P06.2 in progress.

### U-0063 — P06.2 validation-only hybrid comparison

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase06_hybrid_validation.json and notebooks/08_hybrid_recommendation.ipynb record 12 fixed and adaptive trials and comparable K=5/10/20 results for all four frozen standalone baselines.

**Verification** — 5 targeted tests passed in 9.37s.

Adaptive min-max at 10,000 training items led the primary validation metric (0.054706), ahead of ALS (0.049157). Best fixed repeat trial reached 0.048049. The selected hybrid scored 0.001587 on novel NDCG@10, below the best fixed hybrid (0.007047) and Item-KNN (0.006068). Both archived cold popularity strategies had zero NDCG@10 among 14 eligible cold queries. Training-history adaptation used the short regime for 88 warm validation queries. Build exited 0 in 86.06s, peak RSS 733,140 KiB. Live and cached rankings matched. The notebook executed in 9.76s with no persisted outputs.

**Next action** — P06.3 in progress.

### U-0064 — P06.3 reviewed pre-test evaluation lock

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Status** — VERIFIED

reports/phase06_evaluation_lock.json and reports/phase06_freeze_review.md pin all five models, frozen cutoffs, candidate and relevance rules, declared test-input hashes, K=5/10/20, cohort and burst reporting, and the deployment selection rule.

**Verification** — 4 targeted tests passed in 8.46s, full WSL regression 145 passed in 38.29s with 0 failed and 0 skipped.

The builder generated lock SHA-256 f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472. Independent Codex reviewer verdict: PASS for P06.1–P06.3, with no confirmed P0–P3 defects. Read-only reviewer checks reproduced the lock digest, pinned evidence, all 12 trials' six metrics at all K values, shared denominators, and selected live-ranking digest. The full regression and model run are builder evidence. Expected test digests came from the approved feature manifest. Score only after the owner authorizes this lock and the actual test payload hashes are verified.

**Next action** — awaiting owner authorization for test scoring.

### U-0065 — Owner authorized P06.4 under the reviewed lock

**Date** — 2026-12-11 (Asia/Phnom_Penh)

The owner approved P06.4 test scoring only under the exact Phase 06 lock SHA-256 `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472`. The WSL preflight matched the lock and calculated both actual test-input hashes before parsing test records or scoring.

| Test input | Actual SHA-256 | Check against lock |
| --- | --- | --- |
| test_queries.parquet | `7b1ec4689d1fb65438c744d163c8c7f97c131baf2d3888a1cec738ec49ef2708` | Match |
| test_relevance.parquet | `2b063c3001beff0b04dd464bb40302a04e36833bf9d5bd3a56262f68a05709b7` | Match |

The authorization covers five models, both ranking protocols, and aggregate reporting under the approved rules. Test results cannot change the models or selection. P06.5–P06.7, deployment and public release are outside this authorization.

### U-0066 — P06.4 locked test scoring completed

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Status** — VERIFIED under the owner authorization in U-0065. No execution failures or protocol deviations.

Verified lock SHA-256 `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472` and calculated both actual input digests before loading test rows. Both matched.

- `test_queries.parquet` SHA-256 `7b1ec4689d1fb65438c744d163c8c7f97c131baf2d3888a1cec738ec49ef2708` (match).
- `test_relevance.parquet` SHA-256 `2b063c3001beff0b04dd464bb40302a04e36833bf9d5bd3a56262f68a05709b7` (match).

**Execution** — `.venv/bin/python -B scripts/evaluate_models.py --approved-lock-sha256 f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472` in WSL Ubuntu, CPython 3.12.9, with one BLAS thread. The benchmark exited 0 in 165.55s with peak RSS 1,117,912 KiB. 6 targeted tests passed in 8.65s, exit 0. The notebook executed in 9.04s and persists no outputs.

All five models used the same locked training catalog and history masks. Test contained 28,444 queries, with 15,881 repeat-allowed and 15,860 novel eligible queries. 12,563 repeat-allowed and 12,584 novel queries had no catalog positives and were retained in aggregate coverage. The checked output covers all K=5/10/20 metrics, warm and cold cohorts, November 29 UTC and outside-burst slices, fallback, long-tail exposure, and latency. Cold rankings were reused only for the identical empty-history request, and cold initialization timing is recorded separately.

**Evidence** — reports/phase06_test_execution.md, reports/phase06_test_evaluation.json, and notebooks/09_model_evaluation.ipynb record the authorized five-model, two-protocol benchmark, test hashes, cohort and burst results, fallback, and latency. Aggregate JSON SHA-256 `0de3772bac2bf49e0fbe80d10808dd22c640193fa43696db908a1bd525e694f3`. The lock and selected model settings remain unchanged, with no tuning or selection from test scores. Row-level artifacts remain private.

**Next action** — Await owner review and separate authorization before P06.5. P06.5–P06.7 remain pending.

### U-0067 — Owner authorized P06.5 reporting only

**Date** — 2026-12-11 (Asia/Phnom_Penh)

The owner authorized P06.5 test-results analysis and reporting from the verified P06.4 aggregates. The evaluation lock, frozen model configuration, deployment rule, and existing test evidence are preserved. This task covers comparisons, figures and verification of recorded metrics only. P06.6 and P06.7 remain pending separate owner authorization.

### U-0068 — P06.5 test results analysis verified

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Status** — VERIFIED under the reporting-only authorization in U-0067.

reports/phase06_test_analysis.md, reports/figures/phase06_test_comparison.png and scripts/report_phase06_test.py cover both protocols and all three K values, listener and item cohorts, coverage, fallback, latency, date slices and limitations from frozen aggregates. The report distinguishes coverage from accuracy and pooled cached latency from fresh warm and first-cold timing. Exact cache-only latency quantiles, cold-item ranking accuracy, and statistical superiority remain NOT VERIFIED from aggregates.

**Verification** — `.venv/bin/python -B scripts/report_phase06_test.py --check` in WSL CPython 3.12.9 exited 0. The check reproduced the report and figure byte-for-byte, verified 1,620 metric values across 270 model, protocol, scope, cohort and K combinations, reconciled all 30 archived P06.4 metric rows, and checked eligibility, pooled means, catalog and exposure counts, fallback, and both frozen SHA-256 values. An independent read-only parse of the report matched 150 displayed ranking values, verified seven analysis sections and evidence links, and found zero host-path matches. The chart was visually inspected.

The report records the low absolute ranking scores, the identical cold-cohort NDCG, small warm support, differing burst and outside-burst results, limited catalog coverage, and the hybrid warm latency trade-off. No rescore, retraining, configuration change, or selection decision occurred. Tracking.md and UPDATE.md were updated. The P06.4 execution record remains intact.

**Next action** — STOP after P06.5. Await owner review and separate authorization before P06.6. P06.6 and P06.7 remain pending.

### U-0069 — Owner approved P06.5 and authorized P06.6

**Date** — 2026-12-11

The owner approved P06.5 and separately authorized P06.6. Apply the deployment rule from the approved evaluation lock to validation results and existing CPU eligibility requirements. Keep test evidence descriptive and frozen. P06.7 requires separate authorization.

### U-0070 — P06.6 deployment candidate selected and verified

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Scope and status** — P06.6 VERIFIED. Owner approval pending.

**Changes** — Added reports/experiment_results.md, scripts/select_deployment.py and tests/test_deployment_selection.py. Created the private WSL deployment-v1 manifest and updated Tracking.md and UPDATE.md.

**Decision** — All five frozen models met the existing CPU requirements. The predeclared validation rule selected Frozen Hybrid (adaptive_10000_minmax) at repeat-allowed NDCG@10 0.05470609, versus ALS at 0.04915671. Validation p95 was 231.96 ms versus 40.66 ms. The report records both protocols, latency, the load-only memory comparison, operational costs, and test evidence as descriptive only. There is no project latency cap.

**Artifact evidence** — Approved lock SHA-256 `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472`. Private deployment manifest SHA-256 `3aaaa923aa38c94ff1004ce6706695daf68fbcd4a130c3be1231a6cea7b6ca57`. It references existing frozen artifacts and records their hashes and the selected configuration. P06.4 and the scored test aggregate were preserved.

**Verification** — WSL CPython 3.12.9 ran the selector and verified the private manifest in a second run with a test-file open guard. The targeted deployment and lock tests passed (6 passed, 0 failed, 0 skipped, 7.41 seconds). Read-only comparison checked 35 displayed numeric cells, source links, frozen configuration and evidence digests. The load-only checks used frozen dependencies and issued no queries. No full regression or test rescore was run. Concurrent serving throughput and steady-state inference RSS are NOT VERIFIED.

**Tracking and next action** — Phase 06 has 6 of 7 tasks verified and overall progress is 47 of 55. Await owner review of P06.6 and separate P06.7 authorization. No commit, push or deployment occurred.

### U-0071 — Owner approved P06.6 and authorized P06.7

**Date** — 2026-12-11 (Asia/Phnom_Penh)

The owner approved the frozen Hybrid (adaptive_10000_minmax) as the P06.6 deployment candidate, accepting its latency, memory and maintenance costs. The owner separately authorized P06.7 final verification, including targeted and full regressions, frozen artifact and evidence checks, and a non-test recommendation check. The authorization excludes test re-scoring, training, tuning, publication and Phase 07.

### U-0072 — P06.7 verified and Phase 06 ready for owner review

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Status** — P06.7 VERIFIED. Phase 06 owner approval pending.

**Changes** — Added reports/phase06_completion_report.md and scripts/verify_phase06.py. Updated Tracking.md and UPDATE.md. The approved Frozen Hybrid configuration, weights, lock, splits, test aggregate and private artifact files were preserved.

**Verification** — In WSL CPython 3.12.9, the validation-only verifier exited 0 in 91.49s and matched the five ranking hashes and full protocol aggregates. Synthetic warm and unknown-listener checks passed repeat-allowed and novel at K=5, 10 and 20. Deployment verification matched the approved manifest hash, 17 dependencies and their byte counts, 18 source and configuration hashes, and 128 installed dependency pins. Private permissions passed. The aggregate-only report checker matched 1,620 metrics and 30 archived rows and reproduced the report and figure byte-for-byte. The two test input bytes-only hashes matched P06.4 and the approved lock. Nine recorded frozen evidence files matched their pre-verification digests.

**Regression** — Targeted 14 passed (0 failed, 0 skipped) in 8.79s. Full regression 152 passed (0 failed, 0 skipped) in 44.46s. Both exited 0. Commands are in the completion report. The independent reviewer passed the scoped checks with no confirmed P0–P3 defects and performed no scoring. No test re-scoring, training, tuning, Git operation, deployment or release occurred.

**Privacy and limitations** — Eleven scoped artifacts passed the host-path scan. The two saved validation notebook HTML displays reproduced from aggregates, and the final evaluation notebook has no saved outputs. No row-level Parquet or model array payload is tracked. R-003, R-005, R-006 and R-007 remain open. Steady-state inference memory, concurrent throughput and production serving latency remain unverified.

**Next action** — Phase 06 is in review with 7/7 verified tasks and 48/55 verified overall. STOP for owner approval of Phase 06. Phase 07 remains locked pending separate authorization.

### U-0073 — Owner approved and closed Phase 06

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Owner decision** — The owner officially approved Phase 06 and accepted P06.1–P06.7 based on the completion report, regression results, independent review, artifact verification and reproducibility evidence. The accepted regression evidence is 14 targeted tests and 152 full regression tests passed. See reports/phase06_completion_report.md and U-0072.

**Approval conditions** — Freeze the selected Frozen Hybrid (`adaptive_10000_minmax`). Preserve the evaluation lock and all historical test results. Keep all model configurations and artifacts unchanged. Retain all documented limitations and unresolved risks, including R-003, R-005, R-006 and R-007. Keep row-level data and model artifacts private. Additional serving benchmarks are required before claiming production readiness. Steady-state inference memory, concurrent throughput and production serving latency remain unverified.

**Verification and status** — Only Tracking.md and UPDATE.md were updated. The approved evaluation lock, frozen test aggregate and private deployment manifest SHA-256 values matched before and after recording approval. Phase 06 is closed. Overall progress is 6 of 7 phases approved and 48 of 55 tasks verified. Phase 07 remains locked until separately authorized.

### U-0074 — Owner approved the revised P06A objective and authorized P06A.1 only

**Date** — 2026-12-11 (Asia/Phnom_Penh)

The owner approved improving the five existing approaches across data quality and listening history, metadata, cold start, Hybrid quality, discovery, diversity and CPU speed and memory. A sixth model is optional only with specific evidence and separate approval. P06A.1 covers documentation and feasibility auditing. The owner requested Codex as the primary engineer and an independent read-only review from OpenCode.

The Frozen Hybrid (`adaptive_10000_minmax`), historical evaluation evidence, lock and artifacts stay frozen. No acquisition, training, tuning, implementation, deployment, Git commit/push or Phase 07 work is authorized. P06A.2 requires separate owner authorization.

### U-0075 — P06A.1 audit delivered and independent read-only review requested

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Scope and status** — P06A.1 documentation and desk audit complete, builder checks passed. Independent OpenCode verdict pending. P06A.1 remains IMPLEMENTED in Tracking.md pending review. No later tasks authorized.

**Changes** — Updated README.md, Plan.md, Tracking.md, UPDATE.md and AGENTS.md. Added docs/model_development.md, reports/phase06a/feasibility_audit.md and reports/phase06a/evaluation_plan.md. Approval entries U-0073 and earlier remain historical. The audit links official source documentation and distinguishes baseline provenance gaps from available future sources. Evaluation thresholds are predeclared for owner review.

**Builder evidence** — Existing WSL Python 3.12.9 passed 6 targeted tests (0 failed, 0 skipped) in 7.66s using `.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_phase06_lock.py tests/test_deployment_selection.py`. The deployment manifest matched with `.venv/bin/python -B scripts/select_deployment.py --verify`. SHA-256 checks matched the Phase 06 lock and four historical test evidence artifacts. Documentation checks verified workstream IDs, scope, links, chronological UPDATE entries and a scoped host-path scan. The Phase 06 full regression remains historical evidence.

**Independent review** — Requested from the configured read-only OpenCode reviewer using the current confirmed free model. The reviewer opened the project documents and checked aggregate evidence. A final verdict had not returned when this entry was recorded.

**Unresolved** — Existing data provenance and terms, potential history source overlap and sufficient cold cohort support, data and metadata join coverage and accuracy, fresh holdout delivery, and measured serving performance remain open. No external data was acquired, and no model training, tuning, test scoring, deployment, commit or push occurred.

**Next action** — Stop at owner review. P06A.2 and Phase 07 remain locked pending separate authorization.

### U-0076 — P06A.1 independent review addressed and gate evidence verified

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Independent review** — The configured read-only OpenCode reviewer returned PASS WITH WARNINGS, with no confirmed P0 or P1 defects. It inspected only project documents and aggregate evidence and executed no tests or commands. It issued P06A-I01/I02 (fingerprint and completion evidence) and P06A-I03–I06 (status header, resource and memory evidence, MAP formula, and metadata baseline).

**Codex follow-up** — Resolved I01 by verifying the five reference digests and listing them in the audit. I02 was covered by U-0075, appended after the reviewer read the history. Updated the tracker header and task counts (I03), persisted the WSL capacity command and readings and clarified loaded RSS (I04), added the frozen MAP denominator (I05), and documented the Phase 02 and 04 metadata and duplicate baselines (I06). Codex rechecked the amended documentation and evidence. The independent verdict above covers the pre-remediation documents.

**Status and limitations** — P06A.1 is VERIFIED and awaiting owner acceptance. The Phase 06 freeze and its historical approval remain unchanged. P06A is tracked separately at 1 of 7 tasks verified. Source rights, availability and overlap, new joins, cohort support, fresh holdout and serving benchmarks remain unresolved. None of these follow-on investigations were executed.

**Next action** — Stop for owner review of P06A.1. No P06A.2, acquisition, implementation or Phase 07 work without separate authorization.

### U-0077 — Owner accepted P06A.1 and requested the P06A.2 authorization proposal

**Date** — 2026-12-11 (Asia/Phnom_Penh)

**Owner decision** — P06A.1 accepted. Acceptance covers the feasibility audit, proposed evaluation plan, model development workflow, documentation and verification evidence, independent review and documented limitations. P06A.2 acquisition and implementation are not authorized.

**Changes** — Updated Tracking.md and UPDATE.md and created reports/phase06a/p06a2_authorization_request.md. The proposal limits future acquisition to separately authorized official ListenBrainz export lineage and MusicBrainz core metadata. It predeclares the fields, windows, sample and resource caps, identity and overlap rules, match validation, privacy, retention and stop conditions. Spotify and Last.fm remain deferred.

**Documentation verification** — Checked required proposal sections, local evidence links, chronological entry IDs, preservation of prior entry text, acceptance date, and the P06A.2 and Phase 07 gates. No tests, API requests, downloads, account access, joins, training, tuning, evaluation, deployment, commit or push ran. The Frozen Hybrid (`adaptive_10000_minmax`) and frozen Phase 06 evidence remain unchanged.

**Next action** — Stop for owner review of the proposal. Separate explicit P06A.2 source and task authorization is required before acquisition or implementation. Phase 07 remains locked.

## 4. Entry template — copy for each future update

Copy the following template into the end of Section 3, immediately before Section 4. Replace every placeholder with actual information or an explicit NOT RUN / Not applicable. This template is not an executed update.

```markdown
### U-NNNN — Short description

**Date/time:** YYYY-MM-DD HH:MM ±HH:MM  
**Scope:** PNN / PNN.X (or PLAN)  
**Author:** Agent or owner  
**Status:** IN_PROGRESS / IMPLEMENTED / VERIFIED / FAILED / BLOCKED / APPROVAL

**Summary:** What was done and why.

| Change type | File or artifact | Description |
|---|---|---|
| Added/Modified/Removed/Renamed | relative/path | Actual change and reason |

**Implementation details:**
- Behavior, algorithm, configuration or schema changes:
- Before/after comparison where relevant:
- Dependencies and downstream impact:

**Verification:**

| Command or check | Actual result / exit code | Evidence path |
|---|---|---|
| actual command, or NOT RUN | pass/fail/skip counts or measured result | relative/path |

**Data/artifact changes:** input/output counts, dimensions, hashes, split cutoffs or model version where relevant; otherwise Not applicable.

**Decisions and deviations:** what changed from Plan/README, justification, and approval required/received.

**Issues and limitations:** blocker ID, impact, remediation and status (or None identified).

**Git activity:** actual status and any explicitly authorized operation; otherwise None.

**Tracking changes:** task ID and status transition; updated verified task count and phase status.

**Owner approval:** Pending / exact explicit decision and date / Not requested.

**Next action:** next authorized task or stop for phase review.
```

## 5. Phase approval and correction records

Use the same update template for an approval, with the following additional evidence: phase report path; acceptance checklist; unresolved conditions; explicit owner approval or rejection and date; next phase authorization status. Approval does not authorize automatic work in the next phase.

If a previous entry is incorrect, append a new update with the affected update ID, the incorrect claim, corrected result and reason/evidence. Do not rewrite the historical entry or hide a failed run. Update the latest-status table and Tracking.md to reflect the corrected state.
