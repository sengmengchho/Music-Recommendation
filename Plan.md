# Music_Recommendation — Master Implementation Plan

**Version:** 1.0 | **Date:** 2026-12-03 | **Status:** Phase 06 approved and closed. Phase 06A objective approved. P06A.1 audit only authorized. Phase 07 locked.

This plan operationalizes `README.md` for an AI coding agent. `Tracking.md` is the current execution/approval ledger; `UPDATE.md` is the append-only implementation history. Keep all four files at the repository root. The owner approves each phase before the next begins. This plan does not authorize future phases by itself.

## 1. Project scope and baseline

Build a reproducible implicit-feedback recommendation system using prepared ListenBrainz events. Compare four standalone models and one hybrid, then deliver a Streamlit application, notebooks, tests, report and presentation. No audio streaming, raw audio analysis or large-scale external enrichment is required.

| Source file (under `data/raw/`) | Expected raw rows |
|---|---:|
| listenbrainz_2022_prepared.parquet | 1,060,932 |
| listenbrainz_2023_prepared.parquet | 1,260,390 |
| listenbrainz_2024_prepared.parquet | 1,461,927 |
| listenbrainz_2025_prepared.parquet | 1,500,880 |
| listenbrainz_2026_prepared.parquet | 2,810,946 |
| **Total** | **8,095,075** |

Source: owner-confirmed extracted files in `data/raw/`; the original `data.zip` is not required and must not be recreated or downloaded. Each file has 30 top-level fields. These are raw row counts, not unique valid events. `tags` has a scalar INT32 physical representation in 2022–2025 and a nested list in 2026; logical type and values must be audited. Phases 01–03 verified timestamps, user and item counts, data quality and the local environment. The prepared dataset's provenance and licensing remain unverified.

## 2. Execution and approval protocol

```mermaid
flowchart TD
    A[Read README, Plan, Tracking, UPDATE and AGENTS if present] --> B[Confirm authorized phase and scope]
    B --> C[Inspect workspace and plan implementation]
    C --> D[Implement next task in dependency order]
    D --> E[Run relevant tests and validate real outputs]
    E --> F{Acceptance met?}
    F -- No --> G[Record blocker or fix within scope]
    G --> E
    F -- Yes --> H[Update Tracking and append UPDATE entry]
    H --> I{All phase tasks verified?}
    I -- No --> D
    I -- Yes --> J[Write phase report and request owner approval]
    J --> K{Owner approves?}
    K -- No --> L[Address feedback within phase]
    L --> E
    K -- Yes --> M[Record approval; await next phase authorization]
```

- At session start, read the four root files, inspect actual workspace status and confirm the active phase. If instructions conflict, stop affected work and request resolution; never silently change scope.
- Execute tasks in dependency order within the authorized phase. Task-level review may be requested by the owner; otherwise the mandatory approval gate is at phase level. Do not start another phase automatically.
- After each task or material change, update `Tracking.md` and append a dated entry to `UPDATE.md`; link actual evidence, commands and outputs. Keep raw identifiers and secrets out of logs.
- A task is VERIFIED only after its acceptance checks pass. A phase is APPROVED only after explicit owner approval. Failed checks, skipped checks and unexecuted work must remain visible.
- Before phase approval, write `reports/phaseNN_completion_report.md` with task results, created/modified files, commands, actual test output summaries, artifact fingerprints where relevant, decisions, limitations, blockers and next-phase readiness.
- No commit, push, reset, destructive cleanup or deletion of owner files without explicit authorization. Never modify original raw data. Do not publish data or derived artifacts until permitted.
- CPU-first, batch/column-projected processing, sparse matrices and bounded candidate retrieval. Never materialize a dense full user-item or item-item matrix. Measure resources before scaling.
- Notebooks explain; reusable implementations live in `src/`; scripts orchestrate; YAML controls configuration. Avoid fake implementations, invented metrics and silent exceptions.
- Treat the seven-week schedule, Python 3.11/3.12, 80/10/10 allocation, K values and proposed model settings as adjustable defaults. Material changes require documented rationale and owner approval.

## 3. Roadmap and dependencies

| Phase | Target | Prerequisite | Main deliverable |
|---|---|---|---|
| 01 Foundation | Week 1 | Owner authorization | Reproducible setup and manifest |
| 02 Dataset audit and EDA | Week 1 | P01 approved | Full audit and cleaning proposal |
| 03 Preprocessing | Week 2 | P02 approved | Reconciled events and temporal splits |
| 04 Feature engineering | Week 3 | P03 approved | Versioned sparse features and mappings |
| 05 Individual models | Weeks 4–5 | P04 approved | Four trained and validated models |
| 06 Hybrid and evaluation | Week 6 | P05 approved | Final benchmark and model selection |
| 06A Improvement track | Separately gated | P06 closed and explicit task authorization | Feasibility audit, then approved improvements to the five existing approaches |
| 07 Application and delivery | Week 7 | Separate owner authorization | Working demo and final deliverables |

Calendar targets are estimates, not deadlines or permission to bypass gates.

## 4. Phase 01 — Project foundation

**Goal:** establish a safe, reproducible environment; no full EDA, cleaning or training.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P01.1 | Inspect workspace, README, OS, interpreter, CPU/RAM/disk, Git status and existing files. | Environment inventory; risks and conflicts documented. |
| P01.2 | Create missing README directory structure and package initializers without overwriting user work. | Repository tree; distinguish empty/planned modules from working implementations. |
| P01.3 | Create isolated environment, prefer Python 3.11/3.12 where compatible; verify interpreter and activation. | Actual environment path, version and platform; no global installs. |
| P01.4 | Resolve dependencies and record compatible versions; verify imports and dependency consistency. | `requirements.txt`, `pyproject.toml`, import checks, dependency check output. |
| P01.5 | Verify the five authorized extracted Parquet files in `data/raw/`; calculate SHA-256 and record sizes; verify Parquet metadata/readability, total rows and schemas; document schema differences and the extracted files as the source baseline. Do not require, recreate, download or checksum `data.zip`. | `reports/dataset_manifest.json`; five files, sizes, SHA-256, expected total 8,095,075 rows, 30 fields and schema differences verified or discrepancies reported; no fabricated archive checksum. |
| P01.6 | Set portable paths, seed, batch/resource settings, provisional split/model/evaluation defaults. | `configs/data.yaml`, `models.yaml`, `evaluation.yaml`; validated configuration loading. |
| P01.7 | Establish agent rules, setup docs and ignore rules; reconcile README with Plan/Tracking/UPDATE. | `AGENTS.md`, `docs/environment_setup.md`, `.gitignore`; no duplicated conflicting roadmap. |
| P01.8 | Implement/run foundation tests: paths, imports, config, manifest, metadata, counts and checksum consistency. | `tests/test_foundation.py` and real pytest results; no full data scan required. |
| P01.9 | Write phase report, update ledgers, request approval. | `reports/phase01_completion_report.md`; acceptance checklist and unresolved issues. |

**Gate:** isolated environment works; dependency imports pass; raw manifest matches the authorized extracted files and expected metadata or an owner-approved corrected baseline; portable configs and tests pass; raw data unchanged; report complete. Do not advance if discrepancies remain unresolved.

## 5. Phase 02 — Dataset investigation and EDA

**Goal:** inspect actual event values and propose evidence-based cleaning rules; do not produce cleaned training data yet.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P02.1 | Design audit with batch sizes, projected columns, exact/approximate count policy and resource budget; implement reader. | `src/data/load.py`, audit configuration and small fixture tests. |
| P02.2 | Scan every source file; reconcile rows, inspect Arrow types and actual `tags` values by year. | Per-file schemas, null/type profiles and proposed common representation; no silent lossy casts. |
| P02.3 | Audit `timestamp`, `timestamp_utc`, time zones, invalid values, year mismatches, actual date ranges and same-time groups. | Temporal distribution and invalid-time counts; proposed cutoff method. |
| P02.4 | Count users, identifiers, recordings, artists, interactions; investigate null IDs, MBID/MSID conflicts, one-to-many mappings and repeated listens. | Identity/quality tables with exact or explicitly estimated counts. |
| P02.5 | Investigate duplicate flags, metadata conflicts, duration/played validity, provenance fields and genre/tag coverage by year. | Missingness, duplicate candidate and coverage reports; don't equate all repeats with duplicates. |
| P02.6 | Analyze activity, item popularity, long tail, unique user-item pairs and estimated/exact sparsity. | EDA tables/plots, resource feasibility estimates; denominators documented. |
| P02.7 | Investigate dataset provenance, sampling/completeness and license/redistribution rights; protect raw usernames. | Governance notes; unknowns explicitly recorded; no unauthorized publishing. |
| P02.8 | Propose cleaning, exclusions, identity policy and temporal split based on findings; validate audit calculations with fixtures and full row reconciliation. | `src/data/audit.py`, `scripts/audit_data.py`, `notebooks/01_dataset_exploration.ipynb`, `reports/dataset_audit.md`, figures and tests. |
| P02.9 | Produce phase report and request approval of audit and preprocessing policy. | `reports/phase02_completion_report.md`. |

**Gate:** all five files scanned with no unexplained row gaps; coverage/missingness and identity risks quantified; audit tests pass; cleaning and temporal policy approved; governance unknowns documented and data kept private. Any unresolved issue affecting correctness blocks P03.

## 6. Phase 03 — Cleaning, recording identity and chronological splits

**Goal:** transform raw events into traceable, temporally valid datasets. Do not train models.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P03.1 | Define versioned output schema, source-row lineage, approved rules, exclusion reasons and atomic output writing. | Schema contract, fixtures and preprocessing config. |
| P03.2 | Harmonize types per audit, normalize UTC timestamps, validate users/recordings and metadata; resolve `tags` representation. | `src/preprocessing/clean.py`; staged clean events and reason-coded quarantine. |
| P03.3 | Apply approved duplicate/conflict rules; distinguish genuine repeats, retain one deterministic representative for duplicates, account for every exclusion. | Duplicate ledger and per-source reconciliation: input = retained + excluded (mutually exclusive primary reasons). |
| P03.4 | Resolve canonical item keys with valid MBIDs and namespaced MSID fallback; avoid title-only merges; prevent future-derived identity information. | `src/preprocessing/identity.py`, versioned mapping, ambiguity report; as-of-time policy and conflict fixtures. |
| P03.5 | Set global time cutoffs near 80/10/10, keep equal timestamps together, preserve held-out cold users/items and source lineage. | `src/preprocessing/split.py`, `train.parquet`, `validation.parquet`, `test.parquet`, cutoff manifest; strict temporal disjointness and exact row reconciliation. |
| P03.6 | Validate no raw mutations, overlapping events, invalid retained keys or accidental row multiplication; measure warm/cold coverage with training reference. | `scripts/prepare_data.py`, `notebooks/02_data_preprocessing.ipynb`, cleaning/split statistics and pytest evidence. |
| P03.7 | Produce phase report; freeze versioned splits and request approval. | `reports/phase03_completion_report.md`. |

**Gate:** raw counts reconcile with retained/excluded records; canonical identity policy validated and leakage risks addressed; splits disjoint and chronological, with all retained rows accounted for; actual cutoffs/counts and hashes recorded. No model has been trained. Do not tune preprocessing using test outcomes.

## 7. Phase 04 — Feature engineering

**Goal:** construct bounded, versioned, train-only sparse inputs and metadata.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P04.1 | Build deterministic contiguous user and item indices from training events; preserve inverse mappings. | `artifacts/mappings/` files with fingerprints; bijection tests and explicit unseen-ID handling. |
| P04.2 | Aggregate training play counts into CSR interactions; compare stored counts with source events. | `src/features/interactions.py`, sparse matrix and interaction stats; dimensions, nnz, sum and sparsity validated. |
| P04.3 | Build optional log1p/confidence representations, check numerical ranges and library convention before ALS use. | Configured sparse weights; tiny hand-calculated tests, no accidental double confidence scaling. |
| P04.4 | Construct train/as-of-time catalog; select available title, artist, album, genre and tag features; report metadata gaps. | Catalog with canonical keys and provenance; no fabricated features or future interactions. |
| P04.5 | Fit sparse TF-IDF/categorical encoders on training metadata; build aligned item vectors and reusable user-profile logic. | `src/features/content.py`, encoders and sparse content matrix; row alignment and missing-metadata tests. |
| P04.6 | Build fixed query-history/relevance/candidate contracts for evaluation; establish repeat-allowed and discovery eligibility; preserve cold cases. | Evaluation input manifest; leakage and candidate eligibility fixtures; no test model scoring. |
| P04.7 | Benchmark memory, runtime and storage on actual artifacts; verify consistent mappings, schemas, reproducibility and train-only fitting. | `notebooks/03_feature_engineering.ipynb`, feature statistics, artifact manifests and tests. |
| P04.8 | Write report and freeze approved feature artifacts. | `reports/phase04_completion_report.md`. |

**Gate:** matrices and mappings reconcile, encoders fit only permitted data, artifacts reload correctly, leakage/coverage tests pass, resource plan feasible. Freeze input versions before training.

## 8. Phase 05 — Individual recommendation models

**Goal:** implement four comparable models, train on train only and tune on validation only. No test scoring or hybrid tuning in this phase.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P05.1 | Define consistent recommender interface, deterministic ties, candidate filters, Top-N response, fallback behavior and artifact metadata. | Shared model contract and toy tests; same eligible universe for comparison. |
| P05.2 | Implement ranking metrics and validation benchmark, common query/relevance rules and candidate sampling (only if full ranking infeasible). | `src/evaluation/metrics.py`, `benchmark.py`; hand-calculated tests for Precision, Recall, NDCG, MAP and Hit Rate, including empty cases and duplicates. |
| P05.3 | M1 popularity: compare training play-count and distinct-listener ranks; serve cold users. | `src/models/popularity.py`, notebook 04, saved ranks, validation metrics. |
| P05.4 | M2 content-based: sparse cosine, seed-track and user-profile recommendations; handle missing features. | `src/models/content_based.py`, notebook 05, saved content artifacts and validation metrics. |
| P05.5 | M3 Item-KNN: sparse co-listening cosine, support filtering, bounded top-K neighbors. | `src/models/item_knn.py`, notebook 06, neighbors, validation metrics and memory evidence; no dense all-pairs. |
| P05.6 | M4 implicit ALS: verify confidence convention, train factorization, tune factors/regularization/iterations/scaling on validation. | `src/models/als.py`, notebook 07, saved factors, config/seed and validation metrics. |
| P05.7 | Compare all four with identical validation protocol; log hyperparameters, actual runtime, coverage, fallback and latency. | `scripts/train_models.py`, versioned model artifacts, validation leaderboard and reload/consistency tests. |
| P05.8 | Write report and freeze individual model settings for hybrid phase. | `reports/phase05_completion_report.md`. |

**Gate:** all four model implementations and artifacts work; real validation evidence exists; tests pass including unknown/empty users, deterministic ties, invalid candidates and reload checks; no test data used for tuning. If a model is infeasible on measured resources, report and obtain approval for a revised method, not fabricated results.

## 9. Phase 06 — Hybrid recommendation and final evaluation

**Goal:** tune the fifth model on validation, lock evaluation protocol and compare frozen models on untouched test data.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P06.1 | Design candidate union, score normalization, missing-score handling and nonnegative weights summing to one. | Hybrid contract and toy score/fallback examples. |
| P06.2 | Implement M5 hybrid, tune weights on validation NDCG@10, compare with baselines and log search trials. | `src/models/hybrid.py`, `notebooks/08_hybrid_recommendation.ipynb`, selected weights and validation results. |
| P06.3 | Freeze all models, artifact hashes, candidate universe, evaluation queries, relevance, K=5/10/20 and selection rule before test scoring. | Evaluation lock manifest; no tuning after test inspection. |
| P06.4 | Run final benchmark using the same candidate eligibility, histories and relevance across all models; primary repeat-allowed and secondary novel-item discovery. | `scripts/evaluate_models.py`, `notebooks/09_model_evaluation.ipynb`, actual test metrics and denominators; document full ranking or shared sampling. |
| P06.5 | Report warm/cold cohorts, Precision/Recall/NDCG/MAP/Hit Rate, user/catalog coverage, long-tail bias and latency; explain empty relevance, fallback and unseen-item cases. | Comparison tables, plots and run metadata; no unsupported accuracy claims. |
| P06.6 | Select deployment model using predeclared validation-based rule and operational constraints; report test evidence without retuning. | `reports/experiment_results.md`, selected versioned artifact bundle and rationale; hybrid need not win. |
| P06.7 | Validate metric reproducibility, model artifact compatibility and test isolation; produce report and request approval. | `reports/phase06_completion_report.md`. |

**Gate:** identical benchmark conditions, documented denominators and cold cases, validation-only tuning, frozen test run, reproducible artifacts and transparent final selection. If test protocol changes due to a bug, disclose invalidated results and rerun under an approved corrected protocol; never silently optimize against test data.

## 9A. Phase 06A — Improve the existing recommendation system

Phase 06 is closed under U-0073. Phase 06A has its own task ledger, experiment registry and approvals. Its reference is the Frozen Hybrid (`adaptive_10000_minmax`) and four frozen standalone baselines. Preserve the original configurations, artifacts, split, evaluation lock and historical outcomes. A new algorithm requires documented failed or inadequate existing-approach alternatives for a specific limitation and separate owner approval.

| ID | Workstream | Dependencies and acceptance evidence |
|---|---|---|
| P06A.1 | Performance, data quality and listening-history feasibility | Phase 06 closed and audit authorization. Deliver the feasibility audit and predeclared evaluation plan, check frozen fingerprints and request independent read-only OpenCode review. Stop for owner review. |
| P06A.2 | Metadata enrichment and permitted listening-history pilots | Owner accepts P06A.1 and separately approves named sources, data limits and purpose. Record rights, consent, sizing, UTC overlap, join quality, time availability and lineage before any downstream use. |
| P06A.3 | Cold-start personalization | P06A.1 protocol approved, any required P06A.2 inputs approved, and separate task authorization. Compare seed/history scenarios and unknown-item eligibility against the frozen fallback. |
| P06A.4 | Hybrid recommendation quality | P06A.1 protocol and reusable source evidence from approved P06A.2/P06A.3 where applicable, plus separate authorization. Compare existing-source ablations on shared validation queries. |
| P06A.5 | Novel music discovery | Approved P06A.1 protocol and P06A.4 candidate set or locked existing candidates explicitly approved as a substitute. Preserve novelty masking and include Item-KNN as a reference. |
| P06A.6 | Recommendation diversity | Approved P06A.1 protocol and candidate evidence from P06A.4/P06A.5, or an explicitly approved baseline substitute. Report exposure and diversity with ranking guardrails. |
| P06A.7 | CPU inference speed and memory efficiency | Approved P06A.1 benchmark protocol. Profile the frozen reference or an approved P06A.3–P06A.6 candidate. Compare paired ranking parity or predeclared quality trade-offs and measured resource cost. |

P06A.1 authorizes documentation and desk audit only. The owner must separately authorize acquisition, each implementation workstream, and any new holdout scoring after a reviewed lock. Those gates apply even where technical dependencies are already met. Promotion requires separate owner approval, reproducible results and a rollback check. Phase 07 remains locked independently of this track. See [development workflow](docs/model_development.md) and [evaluation plan](reports/phase06a/evaluation_plan.md).

## 10. Phase 07 — Application, testing and final delivery

**Goal:** deliver usable demo and complete academic/engineering documentation without retraining per request.

| ID | Implementation task | Deliverable and verification |
|---|---|---|
| P07.1 | Implement serving layer loading compatible versioned model, mapping and catalog artifacts; validate fingerprints. | `src/serving/recommender.py`, artifact loading tests and helpful error states. |
| P07.2 | Create Streamlit Home, For You, Similar Songs, Explore and Model Comparison pages using real data/metrics. | `app/streamlit_app.py`; no raw usernames, listening histories or copyrighted audio hosting. |
| P07.3 | Implement pseudonymous demo users, short preference profile/seed-song flows and cold-start fallbacks; show ranking explanations and Top-N controls. | Functional recommendation workflows; missing metadata and no-result states tested. |
| P07.4 | Test end-to-end, privacy, eligibility, reproducibility, artifact loading, startup, latency and memory; fix defects within approved scope. | Full pytest results, demo checklist and measured performance; record any skipped tests. |
| P07.5 | Finalize installation, commands, data/model documentation and notebook reproducibility; check ignored data/artifacts and governance. | Updated README/setup docs, final repo tree and authorized distribution plan. |
| P07.6 | Prepare final academic report and presentation with real EDA, methods, metrics, limitations and demo instructions. | `reports/final_report.md`, presentation and figures; no invented results. |
| P07.7 | Run final acceptance review, record release manifest, update Tracking/UPDATE and request final owner approval. | `reports/phase07_completion_report.md`, final release checklist and open issues. |

**Gate:** app works with saved artifacts, automated and manual demo tests pass or explicitly approved exceptions are documented, privacy/governance respected, final report/presentation complete, reproduction instructions verified. Owner alone authorizes release and Git operations.

## 11. Evaluation contract (initial proposal)

- Main task: predict/rank unique recordings listened to in the held-out window; listening is implicit feedback, not a rating.
- Train on earlier events, tune on validation, test after freezing. Use training history for validation; for final test use the same documented as-of-time history rule for every model, with frozen model parameters. Do not use events after the query cutoff. Keep cold cases instead of silently dropping them.
- Primary repeat-allowed; secondary novel discovery excludes observed-history items from candidates **and** relevance. Document zero-relevance users and denominators. Report warm/cold performance and fallback coverage separately.
- Primary tuning metric NDCG@10; report K=5,10,20. Prefer full eligible catalog; if infeasible, fixed comparable negative sampling and disclose that metrics are sampled, not full catalog metrics.
- No predetermined performance target. Success is a fair, reproducible comparison and working application.

## 12. Required evidence and artifact conventions

- `reports/dataset_manifest.json`: source paths, sizes, hashes, schema and row counts.
- `reports/phaseNN_completion_report.md`: task results and gate checks.
- Each derived dataset/model manifest: source fingerprint, configuration, code version or fingerprint, seed, schema/version, output dimensions/counts, checksums, run date and resource measurements as appropriate.
- Test reports: command, exit code, passed/failed/skipped counts and failure explanation. Record not-run explicitly.
- `Tracking.md`: latest state; `UPDATE.md`: chronological append-only change history. Keep IDs identical to this plan.

## 13. Immediate action

Historical initialization instruction. At setup, authorization covered Phase 01 only. The initial workspace may contain just `README.md`, the authorized extracted Parquet files in `data/raw/` and these control documents. The original `data.zip` is not required. The agent must inspect reality rather than assume any directories, dependencies, tests or models already exist.
