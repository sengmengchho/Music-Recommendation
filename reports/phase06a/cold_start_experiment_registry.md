# P06A.3 experiment registry

Registered 2026-12-13 (Asia/Phnom_Penh), before implementation or experiments. Owner authorized Stage A and B only. This registry pins design inputs for the two stages. See the [accepted workstream plan](cold_start_improvement_plan.md) and [evaluation protocol](evaluation_plan.md).

| ID | Scope | Inputs and comparison | Outcome |
| --- | --- | --- | --- |
| P06A3-A01 | Synthetic route verification | Synthetic catalog and contexts only. Compare fallback, sparse seed sources, 1/3/5 prefixes, frozen fusion rules, time and novelty masks, and unsupported routing against explicit expected outputs. | Pending execution at registration. |
| P06A3-B01 | Validation feasibility | Approved Phase 03 training and validation only. Compare frozen listener support and direct-key donor catalog sensitivity under five listener-disjoint folds, SHA-256 seed 42, at the frozen validation start. No scoring or fitting. | Pending execution at registration. |

Configuration SHA-256 `0823d183a19429159d48c98208c963a4c195c60427fef78be91ac5bdd1544c62`. Frozen evaluation lock SHA-256 `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472`. Phase 03 input paths and fingerprints are pinned in the [Phase 03 report](../phase03_completion_report.md). No new source, consent category or row-level export. Rollback consists of ceasing use of this experimental config and code. The frozen model requires no migration.

Stage C would need a separate registration and authorization. Proposed decision endpoints remain novel and repeat-allowed NDCG@10 for seeded discovery and few-listen personalization respectively, with matched donor-fold control, accepted cohort floors, statistical and resource guardrails. Stage A and B generate no effectiveness estimates or runtime ranking evidence.

## Stage A/B execution record

Both registered checks were executed with WSL CPython 3.12.9. Stage A produced synthetic route evidence and relevant regression results. Stage B produced aggregate support counts and a donor feasibility proposal. Both used the registered experimental configuration. [Test record](cold_start_implementation.md) · [Donor feasibility](cold_start_donor_fold_feasibility.md)

| Path | SHA-256 |
| --- | --- |
| `src/models/cold_start.py` | `44bdceef5eb3b912e30f0199646e57252e5ec6071d0e0968eaca8938a88ae497` |
| `src/models/cold_start_bundle.py` | `cb2bd37ca69a9b9da95b41b81ab55cd034ac69b073dce9fd984f71c39a8a6ea5` |
| `scripts/cold_start_feasibility.py` | `8e2af3efb9332fc824fdcd3f79f604c4255ce7f5400fc4a0f41ed068e0dd0226` |
| `tests/test_cold_start.py` | `a382798145519a8d109d08b5cf35ecb2c0b066bdff1ded4861db8d05208e76eb` |
| `reports/phase06a/cold_start_feasibility_evidence.json` | `596fc2fe5ec988e51963ac14be0c10fef25e98cbb1fc3292d5097d7ad46b9d20` |
