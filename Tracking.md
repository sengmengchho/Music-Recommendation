# Music_Recommendation — Progress Tracking

**Last updated:** 2026-12-08 | **Plan version:** 1.0 | **Current phase:** 🔵 P01 (in review)

This is the live status ledger. Read `README.md` and `Plan.md` first. Append implementation history to `UPDATE.md`. The initial status below records planning only, not implementation in the owner's workspace.

## Quick visual guide

| Color | Interpretation | What to do |
|---|---|---|
| 🔴 Red | Failed verification or blocked work | Investigate immediately; consult the fix-first queue |
| 🟠 Orange | High-priority issue or urgent risk | Resolve before dependent work or the relevant gate |
| 🟡 Yellow | Open risk, warning or medium-priority issue | Investigate and schedule remediation |
| 🔵 Blue | Ready or in progress | Continue only within authorized scope |
| 🟣 Purple | Implemented or in review | Verify evidence or request owner review |
| 🟢 Green | Verified or owner-approved | Completed at the stated level |
| ⚪ White | Pending, TODO or not run | Not completed; do not count as progress |
| ⚫ Black | Locked or not authorized | Do not start |

Colored circles are used instead of HTML text colors so they remain readable in GitHub Markdown, VS Code previews and plain text. Always retain the written status; color alone is not sufficient.

## 1. Overall progress

| Measure | Current value |
|---|---|
| Phases approved | ⚪ 0 / 7 (0%) |
| Tasks verified | 🔵 9 / 55 (16%) |
| Active task | Phase 01 in review — third audit PASS WITH WARNINGS; REV3-01/REV3-02 owner decision |
| Next approval gate | Phase 01 |
| Models trained | ⚪ 0 / 5 |
| Test execution | 🟢 32 passed (31.13s) |

Calculate task progress as verified tasks / total tasks; phase progress as approved phases / 7. Do not count planning or file inventory as verified implementation. Update numerators whenever task or approval status changes. If the owner changes scope, update Plan and Tracking together and record it in UPDATE.

## 2. Phase dashboard

| Phase | Objective | Target | Tasks verified | Phase status | Owner approval / date |
|---|---|---|---:|---|---|
| P01 | Foundation | Week 1 | 9/9 | 🔵 IN_REVIEW | ⚪ Pending |
| P02 | Dataset investigation and EDA | Week 1 | 0/9 | ⚫ LOCKED | ⚪ Pending |
| P03 | Cleaning, identity and chronological splits | Week 2 | 0/7 | ⚫ LOCKED | ⚪ Pending |
| P04 | Feature engineering | Week 3 | 0/8 | ⚫ LOCKED | ⚪ Pending |
| P05 | Individual recommendation models | Weeks 4–5 | 0/8 | ⚫ LOCKED | ⚪ Pending |
| P06 | Hybrid and final evaluation | Week 6 | 0/7 | ⚫ LOCKED | ⚪ Pending |
| P07 | Application and final delivery | Week 7 | 0/7 | ⚫ LOCKED | ⚪ Pending |

## 3. Status rules

| Task status | Meaning |
|---|---|
| ⚪ TODO | No implementation verified yet |
| 🔵 IN_PROGRESS | Work underway within authorized scope |
| 🔴 BLOCKED | Cannot continue; reason and next action recorded |
| 🟣 IMPLEMENTED | Code/artifact exists; verification pending |
| 🟢 VERIFIED | Acceptance checks passed and evidence recorded |
| 🔴 FAILED | Verification failed; remediation required |

Phase statuses: LOCKED → READY → IN_PROGRESS → IN_REVIEW → APPROVED. BLOCKED may be used when necessary; return to the appropriate state when resolved. Only owner approval permits APPROVED. A rejected phase returns to IN_PROGRESS or BLOCKED. READY is not approval or an instruction to execute. The owner may authorize the next phase after the preceding phase is APPROVED.

### Fix-first priority rules

Task status and issue priority are separate: a failed test is always 🔴 FAILED, but its remediation priority depends on impact and dependencies.

| Priority | Severity / impact | Resolution policy |
|---|---|---|
| 🔴 P0 — Critical | Raw data corruption/loss, privacy breach, invalid evaluation due to leakage, or a blocker preventing safe continuation | Stop affected work immediately; contain and fix before resuming |
| 🟠 P1 — High | Required task/test failure, broken dependency, or issue blocking phase acceptance | Fix before dependent tasks and phase approval |
| 🟡 P2 — Medium | Non-blocking defect, quality warning or performance concern | Schedule within the relevant phase or obtain explicit deferral approval |
| 🔵 P3 — Low | Minor documentation, cosmetic or optional improvement | Address after higher-priority work within authorized scope |

Sort unresolved issues by P0 → P1 → P2 → P3. Within the same priority, address prerequisite blockers first, then the oldest issue. Reassess priority when new evidence arrives. Never treat an open risk as a confirmed error without evidence. A red status must have a linked issue ID and a next action in the queue below. An optional deferred issue needs a recorded owner decision; mandatory acceptance checks cannot be bypassed.

### Fix-first queue — confirmed issues only

**Current state:** 🟡 Third independent audit complete: **PASS WITH WARNINGS**, no P0/P1. REV2-01/REV2-02 are resolved, but two new P3 residuals are open pending owner authorization: REV3-01 setup-doc mount paths and REV3-02 privacy-test false negatives. Phase 01 remains IN_REVIEW; Phase 02 remains LOCKED.

| Rank | Issue ID | Priority | Affected task | Error / evidence | Next fix action | State |
|---:|---|---|---|---|---|---|
| 1 | E-001 | 🟠 P1 | P01.4 | Windows Smart App Control blocks `implicit==0.7.3` at `_als` import despite `pip check` exit 0; full evidence in `reports/phase01_dependencies.md` | WSL `.venv` with CPython 3.12.9 imports `implicit.als`; `pip check` exit 0; see `reports/phase01_dependencies.md` | 🟢 Resolved |
| 2 | REV-01 | 🟠 P2 | P01.4 | Dependency report still said BLOCKED after the WSL resolution; review evidence inconsistent | Resolution addendum added to `reports/phase01_dependencies.md`; imports and `pip check` rerun; U-0010; report redacted | 🟢 Resolved |
| 3 | REV-02 | 🟠 P2 | P01.6 | Loader accepted any split strategy/grouping/test-scoring string, so unsafe leakage settings could pass validation | `src/config.py` now requires `chronological`, `group_equal_timestamps: true` and `test_scoring: frozen`; 4 negative tests added; 11 config tests pass; U-0011 | 🟢 Resolved |
| 4 | REV-03 | 🟡 P3 | P01.7 | README still instructed the owner to authorize Phase 01; Tracking said P01.9 was pending and listed resolved R-001 as active | README status/next action reconciled; Phase 02 lock explicit; Tracking active task, current state and risk order updated; 9/55 and 9/9 IN_REVIEW retained; U-0012 | 🟢 Resolved |
| 5 | REV-04 | 🟡 P3 | P01.8 | Tests did not pin exact Python 3.12.9, enumerate all five files, assert all live schema claims, check `data.zip` absence or `pip check`, and could skip Git silently | `tests/test_foundation.py` strengthened: 31 passed at that step; final suite 32 passed; exact interpreter, five-file inventory, live schemas, archive absence, `pip check`, Git ignore checks; U-0013 | 🟢 Resolved |
| 6 | REV-05 | 🟡 P3 | P01.5 | UPDATE U-0006 recorded a Windows manifest command while the current manifest records WSL2 | U-0014 clarifies the current WSL2 provenance; U-0006 preserved unchanged; manifest timestamp/tool versions verified | 🟢 Resolved |
| 7 | REV-06 | 🟡 P3 | P01.7 | Reports contained host-specific paths, a local account path and an account-bearing remote URL; privacy claim was too broad | Host paths/account URL redacted from Phase 01 reports; privacy claim corrected; regression test added; reports grep clean; U-0015 | 🟢 Resolved |
| 8 | REV-07 | 🟡 P3 | P01.6/P01.4 | `genre` was used by the content model but missing from `data.columns`; cross-file relationship undocumented | Live schema confirms nullable `large_string` in all five files; `genre` mapped in `data.columns`; loader cross-check and positive/negative tests added; U-0016 | 🟢 Resolved |
| 9 | REV2-01 | 🟡 P3 | P01.7/P01.8 | A bare WSL drive-mount path remained in two reports and the privacy regex only caught the trailing-slash form | Portable wording applied to both reports; privacy test now catches Windows, WSL and Linux account paths; U-0019 | 🟢 Resolved |
| 10 | REV2-02 | 🟡 P3 | P01.7 | `UPDATE.md` retained a historical local account-bearing Python path; reports were clean but the ledger was not scanned | U-0003 path replaced with `<host-python-3.12>` under the owner-authorized narrow exception; no other history entry rewritten; U-0019 | 🟢 Resolved |
| 11 | REV3-01 | 🟡 P3 | P01.7 | `docs/environment_setup.md` still contains machine-specific WSL mount references and a bare Windows drive; docs are outside the privacy scan | Replace with portable wording, extend the scan to `docs/*.md`, rerun privacy/docs checks; **owner authorization required** | 🔴 Open — owner decision |
| 12 | REV3-02 | 🟡 P3 | P01.8 | Privacy regex false negatives: inline-code Linux account paths and WSL-mounted account paths in ledgers are not detected | Broaden the patterns, add synthetic positive cases, preserve the U-0007 non-account exception; **owner authorization required** | 🔴 Open — owner decision |

When an error is discovered, replace the placeholder with actual issue rows (e.g., E-001), ordered by priority. Record the failing command, error or evidence path, exact remediation action and dependent tasks affected. Mark state 🔴 Open, 🔵 Fixing, 🟣 Retest pending, or 🟢 Resolved only after a successful retest. Record the retest evidence and matching UPDATE.md entry. Keep resolved issues in the ledger or archive them with a reference; do not erase history.

## 4. Task tracking

Use relative evidence paths and actual command/results. Replace the dash with evidence only after work occurs. Checkboxes are checked only for VERIFIED tasks. Every ID matches `Plan.md`. Use the exact colored status labels above when updating cells. For example, replace `[ ]` / `⚪ TODO` with `[x]` / `🟢 VERIFIED` only when the acceptance checks pass. For failures, retain `[ ]`, use `🔴 FAILED` or `🔴 BLOCKED`, and link the fix-first queue issue in the evidence column.

### P01 — Foundation

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [x] | P01.1 | Inspect workspace, README, OS, interpreter, CPU/RAM/disk, Git status and existing files. | 🟢 VERIFIED | `reports/phase01_environment.md`: Windows 11, Ryzen 7 6800HS (8C/16T), ~15.26 GiB RAM (~3.42 GiB free), ~129.9 GiB free on D:, Python 3.12.9, branch `TP` at `6d06618a`; no project modifications. |
| [x] | P01.2 | Create missing README directory structure and package initializers without overwriting user work. | 🟢 VERIFIED | Created `configs/`, `docs/`, `notebooks/`, `scripts/`, `app/`, `tests/`, `src/` packages, `artifacts/`, `reports/`, and data staging directories; added package docstrings and `.gitkeep` placeholders. No existing file overwritten. |
| [x] | P01.3 | Create isolated environment, prefer Python 3.11/3.12 where compatible; verify interpreter and activation. | 🟢 VERIFIED | `.venv` created with `py -3.12`; interpreter 3.12.9 at `.venv\Scripts\python.exe`; `sys.prefix` points to `.venv`; PowerShell activation resolves `python` to the venv; pip upgraded to 26.3. |
| [x] | P01.4 | Resolve dependencies and record compatible versions; verify imports and dependency consistency. | 🟢 VERIFIED | WSL Ubuntu 26.04 `.venv` with CPython 3.12.9; all 12 top-level imports including `implicit.als` pass; `pip check` exit 0; `requirements.txt`, `requirements.lock` and `pyproject.toml` recorded. E-001 resolved by D-004. |
| [x] | P01.5 | Verify the five authorized extracted Parquet files; calculate SHA-256, record sizes, verify metadata/readability, total rows and schemas; document the extracted files as the source baseline. Do not require, recreate, download or checksum `data.zip`. | 🟢 VERIFIED | `reports/dataset_manifest.json` via `scripts/generate_manifest.py`: 5 files, 276,198,349 bytes, 8,095,075 rows, 30 fields, all SHA-256 recorded, first-batch readability OK. Schema differences: `tags` INT32/Null vs list<string>; `recording_mbid` and `spotify_reference` string vs large_string in 2026. No archive checksum. |
| [x] | P01.6 | Set portable paths, seed, batch/resource settings, provisional split/model/evaluation defaults. | 🟢 VERIFIED | `configs/data.yaml`, `configs/models.yaml`, `configs/evaluation.yaml` and `src/config.py`; positive load (seeds 42, 5 files, 8,095,075 rows, K=5/10/20) and P01.8 negative-path tests pass. |
| [x] | P01.7 | Establish agent rules, setup docs and ignore rules; reconcile README with Plan/Tracking/UPDATE. | 🟢 VERIFIED | `docs/environment_setup.md`; `README.md` WSL commands, schema differences and roadmap reconciled; `AGENTS.md` WSL rule; `.gitignore` covers `.venv`/`.venv-win`. P01.8 documentation test passes. |
| [x] | P01.8 | Implement/run foundation tests: paths, imports, config, manifest, metadata, counts and checksum consistency. | 🟢 VERIFIED | `tests/test_foundation.py`: `.venv/bin/python -m pytest -q` → **32 passed in 31.13s** (final verification run); covers exact interpreter, all five live schemas, five-file inventory, full SHA-256, Parquet footers, leakage policy, cross-config mappings, archive absence, `pip check`, Git tracking/ignore, report host paths and ledger account paths. |
| [x] | P01.9 | Write phase report, update ledgers, request approval. | 🟢 VERIFIED | `reports/phase01_completion_report.md` written with task results, evidence, gate checklist, risks and owner decision request; Tracking and UPDATE reconciled. |

**Phase report:** `reports/phase01_completion_report.md` — written and self-checked.  
**Gate:** ⚪ Pending (see Plan.md Phase 01).  
**Owner decision:** ⚪ Pending.

### P02 — Dataset investigation and EDA

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [ ] | P02.1 | Design audit with batch sizes, projected columns, exact/approximate count policy and resource budget; implement reader. | ⚪ TODO | — |
| [ ] | P02.2 | Scan every source file; reconcile rows, inspect Arrow types and actual `tags` values by year. | ⚪ TODO | — |
| [ ] | P02.3 | Audit `timestamp`, `timestamp_utc`, time zones, invalid values, year mismatches, actual date ranges and same-time groups. | ⚪ TODO | — |
| [ ] | P02.4 | Count users, identifiers, recordings, artists, interactions; investigate null IDs, MBID/MSID conflicts, one-to-many mappings and repeated listens. | ⚪ TODO | — |
| [ ] | P02.5 | Investigate duplicate flags, metadata conflicts, duration/played validity, provenance fields and genre/tag coverage by year. | ⚪ TODO | — |
| [ ] | P02.6 | Analyze activity, item popularity, long tail, unique user-item pairs and estimated/exact sparsity. | ⚪ TODO | — |
| [ ] | P02.7 | Investigate dataset provenance, sampling/completeness and license/redistribution rights; protect raw usernames. | ⚪ TODO | — |
| [ ] | P02.8 | Propose cleaning, exclusions, identity policy and temporal split based on findings; validate audit calculations with fixtures and full row reconciliation. | ⚪ TODO | — |
| [ ] | P02.9 | Produce phase report and request approval of audit and preprocessing policy. | ⚪ TODO | — |

**Phase report:** `reports/phase02_completion_report.md` — not created/verified.  
**Gate:** ⚪ Pending (see Plan.md Phase 02).  
**Owner decision:** ⚪ Pending.

### P03 — Cleaning, identity and chronological splits

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [ ] | P03.1 | Define versioned output schema, source-row lineage, approved rules, exclusion reasons and atomic output writing. | ⚪ TODO | — |
| [ ] | P03.2 | Harmonize types per audit, normalize UTC timestamps, validate users/recordings and metadata; resolve `tags` representation. | ⚪ TODO | — |
| [ ] | P03.3 | Apply approved duplicate/conflict rules; distinguish genuine repeats, retain one deterministic representative for duplicates, account for every exclusion. | ⚪ TODO | — |
| [ ] | P03.4 | Resolve canonical item keys with valid MBIDs and namespaced MSID fallback; avoid title-only merges; prevent future-derived identity information. | ⚪ TODO | — |
| [ ] | P03.5 | Set global time cutoffs near 80/10/10, keep equal timestamps together, preserve held-out cold users/items and source lineage. | ⚪ TODO | — |
| [ ] | P03.6 | Validate no raw mutations, overlapping events, invalid retained keys or accidental row multiplication; measure warm/cold coverage with training reference. | ⚪ TODO | — |
| [ ] | P03.7 | Produce phase report; freeze versioned splits and request approval. | ⚪ TODO | — |

**Phase report:** `reports/phase03_completion_report.md` — not created/verified.  
**Gate:** ⚪ Pending (see Plan.md Phase 03).  
**Owner decision:** ⚪ Pending.

### P04 — Feature engineering

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [ ] | P04.1 | Build deterministic contiguous user and item indices from training events; preserve inverse mappings. | ⚪ TODO | — |
| [ ] | P04.2 | Aggregate training play counts into CSR interactions; compare stored counts with source events. | ⚪ TODO | — |
| [ ] | P04.3 | Build optional log1p/confidence representations, check numerical ranges and library convention before ALS use. | ⚪ TODO | — |
| [ ] | P04.4 | Construct train/as-of-time catalog; select available title, artist, album, genre and tag features; report metadata gaps. | ⚪ TODO | — |
| [ ] | P04.5 | Fit sparse TF-IDF/categorical encoders on training metadata; build aligned item vectors and reusable user-profile logic. | ⚪ TODO | — |
| [ ] | P04.6 | Build fixed query-history/relevance/candidate contracts for evaluation; establish repeat-allowed and discovery eligibility; preserve cold cases. | ⚪ TODO | — |
| [ ] | P04.7 | Benchmark memory, runtime and storage on actual artifacts; verify consistent mappings, schemas, reproducibility and train-only fitting. | ⚪ TODO | — |
| [ ] | P04.8 | Write report and freeze approved feature artifacts. | ⚪ TODO | — |

**Phase report:** `reports/phase04_completion_report.md` — not created/verified.  
**Gate:** ⚪ Pending (see Plan.md Phase 04).  
**Owner decision:** ⚪ Pending.

### P05 — Individual recommendation models

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [ ] | P05.1 | Define consistent recommender interface, deterministic ties, candidate filters, Top-N response, fallback behavior and artifact metadata. | ⚪ TODO | — |
| [ ] | P05.2 | Implement ranking metrics and validation benchmark, common query/relevance rules and candidate sampling (only if full ranking infeasible). | ⚪ TODO | — |
| [ ] | P05.3 | M1 popularity: compare training play-count and distinct-listener ranks; serve cold users. | ⚪ TODO | — |
| [ ] | P05.4 | M2 content-based: sparse cosine, seed-track and user-profile recommendations; handle missing features. | ⚪ TODO | — |
| [ ] | P05.5 | M3 Item-KNN: sparse co-listening cosine, support filtering, bounded top-K neighbors. | ⚪ TODO | — |
| [ ] | P05.6 | M4 implicit ALS: verify confidence convention, train factorization, tune factors/regularization/iterations/scaling on validation. | ⚪ TODO | — |
| [ ] | P05.7 | Compare all four with identical validation protocol; log hyperparameters, actual runtime, coverage, fallback and latency. | ⚪ TODO | — |
| [ ] | P05.8 | Write report and freeze individual model settings for hybrid phase. | ⚪ TODO | — |

**Phase report:** `reports/phase05_completion_report.md` — not created/verified.  
**Gate:** ⚪ Pending (see Plan.md Phase 05).  
**Owner decision:** ⚪ Pending.

### P06 — Hybrid and final evaluation

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [ ] | P06.1 | Design candidate union, score normalization, missing-score handling and nonnegative weights summing to one. | ⚪ TODO | — |
| [ ] | P06.2 | Implement M5 hybrid, tune weights on validation NDCG@10, compare with baselines and log search trials. | ⚪ TODO | — |
| [ ] | P06.3 | Freeze all models, artifact hashes, candidate universe, evaluation queries, relevance, K=5/10/20 and selection rule before test scoring. | ⚪ TODO | — |
| [ ] | P06.4 | Run final benchmark using the same candidate eligibility, histories and relevance across all models; primary repeat-allowed and secondary novel-item discovery. | ⚪ TODO | — |
| [ ] | P06.5 | Report warm/cold cohorts, Precision/Recall/NDCG/MAP/Hit Rate, user/catalog coverage, long-tail bias and latency; explain empty relevance, fallback and unseen-item cases. | ⚪ TODO | — |
| [ ] | P06.6 | Select deployment model using predeclared validation-based rule and operational constraints; report test evidence without retuning. | ⚪ TODO | — |
| [ ] | P06.7 | Validate metric reproducibility, model artifact compatibility and test isolation; produce report and request approval. | ⚪ TODO | — |

**Phase report:** `reports/phase06_completion_report.md` — not created/verified.  
**Gate:** ⚪ Pending (see Plan.md Phase 06).  
**Owner decision:** ⚪ Pending.

### P07 — Application and final delivery

| Done | Task ID | Task | Status | Evidence / result |
|---|---|---|---|---|
| [ ] | P07.1 | Implement serving layer loading compatible versioned model, mapping and catalog artifacts; validate fingerprints. | ⚪ TODO | — |
| [ ] | P07.2 | Create Streamlit Home, For You, Similar Songs, Explore and Model Comparison pages using real data/metrics. | ⚪ TODO | — |
| [ ] | P07.3 | Implement pseudonymous demo users, short preference profile/seed-song flows and cold-start fallbacks; show ranking explanations and Top-N controls. | ⚪ TODO | — |
| [ ] | P07.4 | Test end-to-end, privacy, eligibility, reproducibility, artifact loading, startup, latency and memory; fix defects within approved scope. | ⚪ TODO | — |
| [ ] | P07.5 | Finalize installation, commands, data/model documentation and notebook reproducibility; check ignored data/artifacts and governance. | ⚪ TODO | — |
| [ ] | P07.6 | Prepare final academic report and presentation with real EDA, methods, metrics, limitations and demo instructions. | ⚪ TODO | — |
| [ ] | P07.7 | Run final acceptance review, record release manifest, update Tracking/UPDATE and request final owner approval. | ⚪ TODO | — |

**Phase report:** `reports/phase07_completion_report.md` — not created/verified.  
**Gate:** ⚪ Pending (see Plan.md Phase 07).  
**Owner decision:** ⚪ Pending.

## 5. Dataset verification snapshot

These values come from the README's footer inspection. P01.5 now records the manifest, SHA-256, sizes, counts and schemas in `reports/dataset_manifest.json`; this is not a value-level audit, which remains P02.

| Item | Expected / previously reported | Local verification |
|---|---|---|
| Prepared Parquet files | 5 (2022–2026 filenames) | 🟢 5 files present (pre-development check) |
| Raw rows | 8,095,075 | 🟢 8,095,075 (pre-development check) |
| Top-level fields | 30 per file | 🟢 30 per file (pre-development check) |
| SHA-256 | Recorded for all five files | 🟢 `reports/dataset_manifest.json` (P01.5) |
| Schema differences | `tags`: INT32/Null (2022–2025) vs list<string> (2026); `recording_mbid` and `spotify_reference`: string vs large_string (2026) | 🟢 Documented in `reports/dataset_manifest.json`; values/harmonization pending P02/P03 |
| Unique users/items | Unknown | ⚪ Pending P02 |
| Invalid/duplicate events | Unknown | ⚪ Pending P02/P03 |
| Split sizes and cutoffs | Proposed 80/10/10; not measured | ⚪ Pending P03 |
| Sparse shape and nnz | Unknown | ⚪ Pending P04 |
| Provenance/redistribution | Not verified | ⚪ Pending P02 |

## 6. Model and evaluation tracker

| Model | Implementation | Validation NDCG@10 | Final test NDCG@10 | Artifact |
|---|---|---|---|---|
| M1 Popularity | ⚪ TODO | ⚪ NOT RUN | ⚪ NOT RUN | — |
| M2 Content-based | ⚪ TODO | ⚪ NOT RUN | ⚪ NOT RUN | — |
| M3 Item-KNN | ⚪ TODO | ⚪ NOT RUN | ⚪ NOT RUN | — |
| M4 Implicit ALS | ⚪ TODO | ⚪ NOT RUN | ⚪ NOT RUN | — |
| M5 Hybrid | ⚪ TODO | ⚪ NOT RUN | ⚪ NOT RUN | — |

Track all metrics, cohort sizes, coverage and latency in phase reports and `reports/experiment_results.md`. Do not replace missing results with zeros. Test results stay NOT RUN until the P06 freeze gate is met.

## 7. Blockers, risks and decisions

| ID | Kind | Description | Action / phase | State |
|---|---|---|---|---|
| R-001 | Risk | Windows Smart App Control blocks `implicit==0.7.3`; the Windows Python 3.12.9 `.venv` otherwise imports OK and WSL imports the full stack | E-001: resolved by WSL CPython 3.12.9; `implicit.als` imports and `pip check` passes | 🟢 Resolved |
| R-002 | Risk | Schema differences confirmed: `tags` INT32/Null vs list<string>; `recording_mbid` and `spotify_reference` string vs large_string in 2026 | Inspect actual values P02; harmonize P03 | 🟡 Open |
| R-003 | Risk | Dataset provenance/licensing not verified | Investigate P02.7; keep private until authorized | 🟡 Open |
| R-004 | Risk | User/item cardinality and resource cost unknown | Audit P02, benchmark P04/P05 | 🟡 Open |
| D-001 | Proposed decision | Seven phases, phase approval gates, CPU-first approach | Owner review | ⚪ Pending |
| D-002 | Proposed decision | Temporal 80/10/10, K=5/10/20, validation NDCG@10 | Verify and approve at relevant gates | ⚪ Pending |
| D-003 | Owner-approved decision | Five extracted Parquet files in `data/raw/` are the authorized source dataset; `data.zip` is not required, must not be recreated/downloaded, and no archive checksum may be fabricated | Recorded 2026-12-06; apply to P01.5 and all later work | 🟢 Approved |
| D-004 | Owner-approved decision | Use WSL Ubuntu 26.04 with CPython 3.12.9 as the project environment; Windows Smart App Control stays enabled and the Windows `.venv` is retained as `.venv-win` for reference | Recorded 2026-12-06; apply to P01.4–P01.9 and all later work | 🟢 Approved |

No confirmed local implementation blocker has been established; open risks are not claims of failure. Add new IDs and evidence as discovered.

### Risk investigation order (provisional)

| Order | Risk | Priority | Reason / next action |
|---:|---|---|---|
| 1 | R-002 | 🟠 P1 | Verify schemas in P01/P02 before harmonizing data in P03. |
| 2 | R-003 | 🟠 P1 | Keep data private; verify provenance and redistribution rights in P02.7 before any publication. |
| 3 | R-004 | 🟡 P2 | Measure cardinalities and resource needs in P02; escalate if memory/storage blocks execution. |

R-001 (Windows `implicit` block) is resolved by D-004/E-001 and is not an active risk.

These priorities are proposed investigation priorities, not confirmed defects. Follow the authorized task order; do not start a locked phase to investigate a risk. If evidence establishes a confirmed issue, add it to the fix-first queue and reassess severity.

## 8. Owner approval ledger

| Phase | Report | Decision | Owner/date | Conditions or feedback |
|---|---|---|---|---|
| P01 | reports/phase01_completion_report.md | ⚪ Pending | — | — |
| P02 | reports/phase02_completion_report.md | ⚪ Pending | — | — |
| P03 | reports/phase03_completion_report.md | ⚪ Pending | — | — |
| P04 | reports/phase04_completion_report.md | ⚪ Pending | — | — |
| P05 | reports/phase05_completion_report.md | ⚪ Pending | — | — |
| P06 | reports/phase06_completion_report.md | ⚪ Pending | — | — |
| P07 | reports/phase07_completion_report.md | ⚪ Pending | — | — |

An agent may record explicit approval received from the owner, but cannot grant it on the owner's behalf. Preserve approval evidence or the owner's exact decision in UPDATE without private information.

## 9. Session handoff

- Last completed action: third independent read-only audit completed with **PASS WITH WARNINGS**; REV2-01/REV2-02 resolved; two new P3 residuals (REV3-01, REV3-02) await owner authorization.
- Last verified implementation task: P01.9.
- Next action: owner decision on Phase 01 and whether to authorize REV3-01/REV3-02; Phase 02 stays locked until explicit approval.
- Current phase report: `reports/phase01_completion_report.md` — IN_REVIEW.
- Tests: 32 passed in 31.13s (`.venv/bin/python -m pytest -q`, final verification run); targeted privacy/docs 2 passed in 1.87s; `pip check` clean; all five SHA-256 values match the manifest.
- Git history check: 73 reachable commits searched; the redacted account path was not present in any commit or in the current working diff.
- Git operations: no commit, push, reset or GC in this phase; Phase 01 files remain uncommitted for owner review. Residual unreachable Phase 00 objects remain untouched.

After each session: update this section, task rows, dashboard, color-coded statuses, fix-first queue and blockers; append the matching UPDATE entry. Keep priority order current and do not count failed, blocked or unverified tasks as completed. Never mark a phase approved based on the agent's own report.
