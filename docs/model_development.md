# Phase 06A model development

Phase 06 is approved and closed. The five frozen approaches are Popularity, Content-based, Item-KNN, Implicit ALS and the Frozen Hybrid (`adaptive_10000_minmax`). Use the Hybrid as the main reference and preserve all four standalone baselines. The [evaluation lock](../reports/phase06_evaluation_lock.json), historical [test aggregate](../reports/phase06_test_evaluation.json), [selection report](../reports/experiment_results.md), and private versioned bundles remain immutable. Phase 06A has no sixth-model requirement. A proposal for a new algorithm must identify the specific failure mode, show results for reasonable existing-approach alternatives on matched validation, quantify the remaining gap, and obtain separate owner approval.

## Authority and workflow

| Gate | Required decision and evidence |
| --- | --- |
| Feasibility | P06A.1 is the authorized desk audit. Codex prepares documents and a proposed protocol. An independent read-only OpenCode reviewer checks the evidence. Stop for owner review. |
| Source acquisition | Owner approves each exact source, access method, terms snapshot, permitted fields, consent basis, purpose, conditions for deletion and retention, sample cap and private storage destination. |
| Implementation | Owner authorizes each workstream after its prerequisites. Register the experiment and acceptance margins before running. Keep comparisons validation-only and preserve frozen references. |
| Untouched holdout | Owner approves a fresh dataset/split and an independently reviewed evaluation lock with exact hashes and scope. Separate authorization is required to score. |
| Promotion and rollback | Owner approves an evidence-backed candidate and separate release scope after parity or quality checks, serving benchmarks, privacy review and rollback verification. Phase 07 requires separate authorization. |

The [plan](../Plan.md#9a-phase-06a--improve-the-existing-recommendation-system) defines the seven workstreams and dependencies. The [evaluation plan](../reports/phase06a/evaluation_plan.md) predeclares proposed evidence bars. Use versioned manifests in private WSL storage for data and model artifacts. Shared documentation carries aggregate evidence and fingerprints.

## Experiment registry

Create the registry only when an implementation workstream is authorized. Use one immutable entry per experiment ID and append status updates, including failed and abandoned experiments. Keep the registry private whenever entries carry non-public identifiers. Record:

- Task ID, authorization entry, date and time in UTC, owner, hypothesis, comparison and preregistered primary outcome, minimum support, stopping rule and acceptance margins.
- Frozen control, candidate ID, parameters, candidate masks, model configuration and source fingerprints, feature and training splits, data versions and SHA-256 digests.
- Commands, source revision or file-level hashes for a dirty workspace, dependency and interpreter fingerprints, seeds, WSL host profile, BLAS/concurrency settings, elapsed time, memory and artifact sizes.
- Query and eligibility counts, ranking and operational summaries, uncertainty, deviations, review decision, links to private manifests and public-safe evidence, and rollback reference.

## Data lineage and reproducibility

Record source entity, extraction time, coverage, snapshot/version, policy URL and version, permitted fields, scope of consent, retention, source SHA-256 and arrival time. Preserve source ordinals and separate direct identity observations from learned mappings. Record match method, time of availability, conflict disposition, deduplication reasons, source-to-output row counts and hashes for every derived stage. Profile overlap before accepting added rows. Any cross-service listener link requires a verified first-party linkage with explicit consent and separate private custody. Raw history, keys and row-level derivatives stay private and outside Git.

Record UTC prediction, event and availability times. Fit any learned transform, alias, feature or candidate calibration on allowed training data only. Reproduce run identities and metrics on approved non-test fixtures. When an input or source-policy change invalidates a result, supersede the registry entry and require new approval for any affected gate.

## Rollback

Each candidate gets a new artifact version and its own manifest. Preserve the frozen Phase 06 bundle as the reference. Before any later promotion, check an isolated rollback to the last approved bundle, verify all digests, and confirm both protocols and fallback with non-test fixtures. Record the rollback command, trigger, evidence and responsible owner. A failed dependency check or unapproved change blocks promotion. Phase 06A.1 creates no registry entries for executed experiments, model artifacts, deployment pointers or production state.
