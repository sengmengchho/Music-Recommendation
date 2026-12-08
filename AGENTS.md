# AGENTS.md — Music_Recommendation

Repository-wide instructions for OpenCode and other coding agents. Follow these rules on every session. Keep work focused, evidence-based and reproducible.

## 1. Project context

- Build a Python implicit-feedback music recommender using prepared ListenBrainz data, not the old Last.fm pipeline.
- The authorized source dataset is the five extracted Parquet files in `data/raw/` (2022–2026), totaling 8,095,075 raw rows and 30 top-level fields per file. The owner confirmed these files as the baseline; the original `data.zip` is not required, must not be recreated or downloaded, and must not be checksummed as if it were the source. Verify the extracted files directly; these are not unique or cleaned event counts.
- Compare popularity, content-based, Item-KNN, implicit ALS and hybrid models; deliver a Streamlit app.
- No audio playback, external enrichment or paid inference is required for the planned recommender.

## 2. Free-model and context policy

- Use only the owner's explicitly selected free OpenCode model. Do not select a paid model, paid API, paid fallback, subscription or external inference service. If a free model is unavailable or rate limited, save the handoff and report the blocker.
- Do not change model/provider configuration or enable paid services without explicit owner authorization. Do not assume that a model is free based only on its name.
- Work on one task or small coherent change at a time. Avoid parallel agents, repeated reviews and large context dumps by default.
- Use targeted searches, file ranges, schema/metadata inspection and concise command output. Read relevant code before editing; never paste full datasets, large notebooks or logs into model context.
- Persist evidence and a short handoff on disk. On a new session or after context compaction, recover state from Tracking.md and the latest UPDATE.md entries. Do not redo verified work without a reason.
- This policy is an instruction, not a billing or permission enforcement mechanism. The owner controls actual model selection and account settings.

## 3. Sources of truth and authorization

At session start, consult `README.md`, `Plan.md`, `Tracking.md` and `UPDATE.md`. Read project scope, execution rules, the current phase's tasks/gate, tracker state and recent log/handoff. Read any additional relevant sections before acting.

| File | Purpose |
|---|---|
| README.md | Requirements, architecture, project structure |
| Plan.md | 7 phases, 55 task IDs, deliverables and gates |
| Tracking.md | Current task/phase states, risks, fix-first queue, owner approvals |
| UPDATE.md | Append-only change history and mutable latest-status summary |
| AGENTS.md | Operating and quality rules |

- Explicit owner authorization defines current scope. READY is not authorization; previous phase approval does not automatically authorize the next phase.
- Follow the authorized tasks in dependency order. If instructions or evidence conflict, report the conflict and stop affected work; do not silently change requirements or task IDs.
- Use the exact Plan task IDs (e.g. P01.1). Do not approve your own phase, bypass mandatory acceptance checks or start a future phase.
- Do not overwrite owner work or perform commits, pushes, resets, destructive cleanup or external uploads without explicit permission. Never modify original raw data, even during authorized development.

## 4. Task execution loop

1. Inspect actual workspace, current state and task acceptance criteria.
2. Give a brief plan: task ID, intended changes, verification and risks.
3. Mark the active task IN_PROGRESS in Tracking.md. Implement the smallest complete change that satisfies its requirements.
4. Run relevant tests and validate real outputs. Record commands, exit codes, pass/fail/skip counts, evidence paths and resource measurements where applicable.
5. Update Tracking.md and append a sequential UPDATE.md entry for completed tasks, failed verification, material decisions and resolved blockers.
6. Continue only with authorized tasks whose dependencies are satisfied. At the phase boundary, produce `reports/phaseNN_completion_report.md` and stop for owner review.

## 5. Progress and fix-first rules

Use existing Tracking.md labels and maintain its dashboard, evidence links, issue queue and session handoff.

| Task status | Meaning |
|---|---|
| ⚪ TODO | Not verified or started |
| 🔵 IN_PROGRESS | Authorized work underway |
| 🟣 IMPLEMENTED | Code/artifact exists; checks pending |
| 🟢 VERIFIED | Acceptance checks passed with evidence |
| 🔴 FAILED | Verification failed |
| 🔴 BLOCKED | Cannot safely continue |

Phase states: LOCKED → READY → IN_PROGRESS → IN_REVIEW → APPROVED; BLOCKED when necessary. Only the owner can approve. Count only VERIFIED tasks in task progress and APPROVED phases in phase progress.

Every failed or blocked task needs a linked issue ID, evidence and next fix action:

| Priority | Impact and action |
|---|---|
| 🔴 P0 | Corruption, leakage, privacy breach or unsafe continuation: stop affected work and fix first |
| 🟠 P1 | Required test/functionality/dependency failure: fix before dependent tasks and approval |
| 🟡 P2 | Non-blocking defect or performance risk: fix within phase or obtain explicit deferral |
| 🔵 P3 | Minor documentation or cosmetic issue: fix after higher priorities |

Order issues P0 → P1 → P2 → P3; within priority, prerequisite blockers first, then oldest. Record cause, remediation and actual retest evidence before resolving. Never hide failures, count skipped checks as passing or invent statistics.

## 6. Engineering and data safeguards

- Follow README structure; reusable logic in `src/`, orchestration in `scripts/`, explanations in `notebooks/`, settings in `configs/`, evidence in `reports/`, and tests in `tests/`.
- Run the project in WSL Ubuntu with CPython 3.12.9 (`docs/environment_setup.md`). Native Windows `implicit` is blocked by Smart App Control (D-004); do not disable the OS policy.
- Use portable relative paths, isolated `.venv`, compatible dependencies, deterministic seeds and versioned artifacts. Prefer Python 3.11/3.12 only where compatible. Do not install globally or add unnecessary dependencies.
- CPU-first; inspect RAM/disk before scaling. Use PyArrow metadata, column projection, bounded batches, sparse CSR matrices and bounded candidate retrieval. Never create dense full user-item/item-item matrices or load all raw files into memory without measured justification and approval.
- Verify SHA-256 and Parquet metadata for the five authorized extracted files, preserve the raw files and use source lineage. Do not require, recreate or download `data.zip`; do not fabricate an archive checksum. Treat the earlier scalar vs 2026 nested `tags` representation as a known difference to audit, not proof of null-only values.
- Reconcile each raw event to retained or reason-coded excluded records; preserve genuine repeated listens. Validate MBID/MSID identities, avoid title-only merges and future-derived identity information.
- Keep usernames, raw listener histories, secrets and private records out of prompts, logs, reports, Git and public UI. Use synthetic fixtures or aggregate statistics in shared evidence.
- Keep notebooks reproducible; put tested production logic in modules, not duplicated notebook cells. Use explicit errors, small test fixtures, atomic outputs where appropriate and artifact manifests with source/config hashes and dimensions.

## 7. ML and evaluation safeguards

- Treat listens as implicit feedback, not explicit ratings. Do not fabricate audio features.
- Use strictly chronological, disjoint splits with equal timestamps grouped. The 80/10/10 allocation is provisional. Preserve cold users/items and document eligibility, cutoffs and row reconciliation.
- Fit mappings, encoders, models and any learned features on permitted training/as-of-time data. Tune on validation only; no test scoring before the Phase 06 freeze. No tuning after final test inspection.
- Keep candidate sets, query history, relevance, tie-breaking and metric denominators comparable. Evaluate repeat-allowed and novel-item discovery separately; distinguish full ranking from sampled evaluation. Report cold-start fallback, coverage, runtime and limitations.
- Follow the Plan evaluation contract: NDCG@10 for initial tuning, K=5/10/20, Precision/Recall/NDCG/MAP/Hit Rate, coverage and applicable cohort results. Never claim the hybrid must win.
- Verify ALS confidence conventions, sparse dimensions, mapping alignment, artifact reload and hand-calculated ranking metrics before trusting full-scale runs.

## 8. Seven phase boundaries

| Phase | Scope boundary |
|---|---|
| P01 Foundation | Setup, manifest, configs, rules and smoke tests; no full EDA or training |
| P02 Dataset audit/EDA | Read-only analysis and cleaning proposal; no production cleaning |
| P03 Preprocessing | Harmonize, reconcile, resolve identity and split; no model training |
| P04 Features | Train/as-of-time mappings, sparse features and evaluation contracts |
| P05 Standalone models | Four models; train/validation only, no test scoring or hybrid tuning |
| P06 Hybrid and evaluation | Validation tuning, freeze, final test comparison, deployment selection |
| P07 Application and delivery | Serving, Streamlit, integration tests, final documentation and release review |

Use exact task details and acceptance gates from Plan.md instead of expanding scope.

## 9. Review, handoff and approval

- Self-check actual changes against acceptance criteria. An independent `@reviewer` is optional if configured and authorized; use only a confirmed free model and a bounded review scope. Reviewer findings are evidence, not owner approval.
- Phase report must include task IDs, files created/modified, checks and actual results, data/artifact evidence, technical decisions, unresolved issues and readiness.
- Keep UPDATE.md history append-only; update its latest-status summary and Tracking.md consistently. Log corrections as new entries, not silent rewrites.
- Before ending a session, record current task, last verified task, relevant evidence, open issues, next authorized action and approval status. If blocked, state what the owner needs to decide. Do not claim completion without checks.
- At phase completion return a concise summary: status, task IDs, tests, issues in priority order, report path and requested owner decision. STOP. Wait for explicit approval and next-phase authorization.

## 10. Starting state

The supplied control documents record planning only (0/55 verified tasks, 0/7 approved phases). Inspect current local state rather than assuming this snapshot is still current. If unchanged and the owner authorizes P01, start with P01.1. Do not mark P01.7 complete just because this file exists; verify its full deliverables.
