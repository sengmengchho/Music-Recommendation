# AGENTS.md — Music_Recommendation

Shared repository-wide instructions for OpenCode, Codex and other authorized coding agents. Follow these rules on every session. Keep work focused, evidence-based and reproducible.

## 1. Project context

- Build a Python implicit-feedback music recommender using prepared ListenBrainz data, not the old Last.fm pipeline.
- Owner decision D-003: the five existing `data/raw/listenbrainz_{year}_prepared.parquet` files (2022–2026) are the authorized source baseline, totaling 8,095,075 raw rows and 30 top-level fields per file. These are not unique or cleaned event counts. Preserve the files and reuse the verified manifest; no original ZIP is required, and do not recreate, download or hash `data.zip`.
- Compare popularity, content-based, Item-KNN, implicit ALS and hybrid models; deliver a Streamlit app.
- No audio playback, external enrichment or paid inference is required for the planned recommender.

## 2. Agent selection, usage limits and incremental development

- Shared rules apply equally to OpenCode and Codex. Use the owner-selected session/model; do not pin or change it without explicit approval. OpenCode: use only a confirmed free model, no paid fallback. Codex: use the owner's selected Codex model/account entitlement; Codex is subject to its own usage limits and is not covered by OpenCode's free-model policy. Neither agent may add paid APIs, external inference, subscriptions or additional providers without explicit authorization.
- If quota, access or model availability blocks work, save a concise handoff and stop. Never silently switch providers. The owner controls billing and account settings; these instructions do not enforce cost limits.
- Work on one task or coherent change at a time. No concurrent builders or automatic agent swarms. Invoke at most one independent reviewer at a time and only when authorized.
- On resume or context compaction, recover the latest authorized task from Tracking.md and recent UPDATE.md entries; check relevant Plan.md and README.md sections. Inspect actual changed files and dependencies. Do not restart completed phases, rebuild verified artifacts, reinstall dependencies or recompute expensive results without a material reason or a required checkpoint.
- Reuse verified evidence if its inputs, code, config, environment and assumptions remain valid. Reopen affected tasks when changes or new evidence invalidate results. Do not skip required checks to save tokens.
- Run targeted tests per task; run required regression/integrity checks at phase gates and after consequential changes. Review only the current phase, changed dependencies, unresolved findings and new risks. Retest prior findings only when affected or explicitly required. No repeated full-project audit solely to clear minor warnings.
- Use targeted searches, relevant file ranges, bounded metadata reads and concise output. Never send full datasets, private records, large notebooks or logs into prompts. Persist actual evidence and a short handoff on disk.
- OpenCode-specific permissions live in opencode.json and .opencode/agents/reviewer.md. Codex-specific configuration lives in .codex/. Neither runtime's permissions automatically carry over to the other. Do not modify either runtime configuration without authorization; do not bypass security controls.

## 3. Sources of truth and authorization

At session start, consult `Tracking.md` and the latest entries/handoff in `UPDATE.md` first, then relevant sections of `Plan.md` and `README.md`. Read the current authorization, dependencies, task acceptance criteria and gate. The local ledgers and explicit owner decisions are authoritative for current progress, not older conversation summaries or this file.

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
- Do not overwrite owner work or perform commits, pushes, amendments, resets, history rewriting, destructive cleanup or external uploads without explicit permission. No Git garbage collection or reflog expiry under the current policy. Restrict work to the Music_Recommendation project; the parent Git repository and unrelated musicmatch-ai submodule are not implementation targets. Never modify original raw data, even during authorized development.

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
- Owner decision D-004: use the existing WSL Ubuntu environment and project `.venv` with CPython 3.12.9. From a WSL terminal in the project root use `.venv/bin/python` (or activate with `source .venv/bin/activate`). Verify the interpreter before execution; do not silently use Windows-native Python. Keep Windows Smart App Control enabled and retain `.venv-win/` without deletion. Reuse the verified dependency pins/lock (including pandas 3.0.6) unless an authorized change is required. Use portable paths, deterministic seeds and versioned artifacts; no global installs. If the environment cannot be accessed, report the blocker instead of rebuilding it.
- CPU-first; inspect RAM/disk before scaling. Use PyArrow metadata, column projection, bounded batches, sparse CSR matrices and bounded candidate retrieval. Never create dense full user-item/item-item matrices or load all raw files into memory without measured justification and approval.
- Use `reports/dataset_manifest.json` and per-file SHA-256, schema and Parquet metadata checks at required integrity checkpoints. Preserve the five raw files and source lineage. Known footer differences: `tags` is Arrow null in 2022–2025 versus list<string> in 2026; `recording_mbid` and `spotify_reference` change from string to large_string in 2026. Audit actual values before making cleaning decisions. Keep raw files outside Git; check ignore/tracking status when needed.
- Reconcile each raw event to retained or reason-coded excluded records; preserve genuine repeated listens. Validate MBID/MSID identities, avoid title-only merges and future-derived identity information.
- Keep usernames, raw listener histories, secrets and private records out of prompts, logs, reports, Git and public UI. Use synthetic fixtures or aggregate statistics in shared evidence. Do not read or edit credential files (.env, keys, credentials, service accounts, Streamlit secrets), except approved non-secret templates. Keep host-specific account paths and account-bearing URLs out of shared artifacts. Respect the open/deferred privacy findings in Tracking.md; no publishing until they and provenance/licensing gates are cleared.
- Keep notebooks reproducible; put tested production logic in modules, not duplicated notebook cells. Use explicit errors, small test fixtures, atomic outputs where appropriate and artifact manifests with source/config hashes and dimensions.

## 7. ML and evaluation safeguards

- Treat listens as implicit feedback, not explicit ratings. Do not fabricate audio features.
- Use strictly chronological, disjoint splits with equal timestamps grouped. The 80/10/10 allocation is provisional. Preserve strict config validation for chronological splitting, equal timestamp grouping and frozen test scoring. Preserve cold users/items and document eligibility, cutoffs and row reconciliation.
- Fit mappings, encoders, models and any learned features on permitted training/as-of-time data. Tune on validation only; no test scoring before the Phase 06 freeze. No tuning after final test inspection.
- Keep candidate sets, query history, relevance, tie-breaking and metric denominators comparable. Evaluate repeat-allowed and novel-item discovery separately; distinguish full ranking from sampled evaluation. Report cold-start fallback, coverage, runtime and limitations.
- Follow the Plan evaluation contract: NDCG@10 for initial tuning, K=5/10/20, Precision/Recall/NDCG/MAP/Hit Rate, coverage and applicable cohort results. Never claim the hybrid must win.
- Verify ALS confidence conventions, sparse dimensions, mapping alignment, artifact reload and hand-calculated ranking metrics before trusting full-scale runs.

## 8. Phase boundaries and the Phase 06A track

| Phase | Scope boundary |
|---|---|
| P01 Foundation | Setup, manifest, configs, rules and smoke tests; no full EDA or training |
| P02 Dataset audit/EDA | Read-only analysis and cleaning proposal; no production cleaning |
| P03 Preprocessing | Harmonize, reconcile, resolve identity and split; no model training |
| P04 Features | Train/as-of-time mappings, sparse features and evaluation contracts |
| P05 Standalone models | Four models; train/validation only, no test scoring or hybrid tuning |
| P06 Hybrid and evaluation | Validation tuning, freeze, final test comparison, deployment selection |
| P06A Improvement track | Separate authorization for each task. P06A.1 covers documentation and feasibility only. Frozen Phase 06 remains the reference. |
| P07 Application and delivery | Serving, Streamlit, integration tests, final documentation and release review |

Use exact task details and acceptance gates from Plan.md instead of expanding scope.

For P06A use [model development rules](docs/model_development.md). Register experiments before running them. Keep approved source, consent, lineage, snapshot, split and artifact fingerprints, validation eligibility, reproduction steps and rollback evidence. Keep Phase 06 immutable and historical test evidence descriptive. Codex leads the authorized documentation and audit. Request the owner-authorized independent read-only OpenCode review at the P06A.1 gate using the configured reviewer and confirmed free model. Give the reviewer aggregate documents and evidence only. Phase 07 requires separate authorization.

## 9. Review, handoff and approval

- Self-check actual changes against acceptance criteria. Invoke the configured reviewer only if authorized/required by the plan or owner. In OpenCode use the approved free model; in Codex use the selected session model. Review the current phase or requested change, not all prior phases. Distinguish reviewer-executed checks from Build Agent evidence. Reviewer findings are evidence, not owner approval. P0/P1 must be resolved before approval; P2/P3 may be explicitly deferred by the owner with rationale, conditions and a deadline or release gate. Do not endlessly repeat audits for accepted non-blocking findings.
- Phase report must include task IDs, files created/modified, checks and actual results, data/artifact evidence, technical decisions, unresolved issues and readiness.
- Keep UPDATE.md history append-only; update its latest-status summary and Tracking.md consistently. Log corrections as new entries, not silent rewrites. Historical redaction is allowed only with an explicit narrow owner exception; record what was changed without repeating sensitive content.
- Before ending a session, record current task, last verified task, relevant evidence, open issues, next authorized action and approval status. If blocked, state what the owner needs to decide. Do not claim completion without checks.
- At phase completion return a concise summary: status, task IDs, tests, issues in priority order, report path and requested owner decision. STOP. Wait for explicit approval and next-phase authorization.

## 10. Handoff between coding agents

- This file does not authorize any implementation phase or change current progress. Never infer approval from a recommendation in a chat. Use the latest local Tracking.md and explicit owner authorization.
- When switching agents, first perform a read-only handover: summarize active phase, verified progress, latest evidence, unresolved/deferred issues, next authorized task, environment and any conflicting rules. Do not run a full audit, modify files or repeat completed work during handover.
- If progress or approval is ambiguous, report the discrepancy before changing state. Only the owner can approve a phase and authorize the next one.
- Stop the previous builder before another agent writes to the same working tree. Preserve all local changes and handoff evidence; never create a fresh checkout, worktree or environment simply to resume.
