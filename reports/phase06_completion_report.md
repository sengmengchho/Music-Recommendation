# Phase 06 completion report — Hybrid recommendation and evaluation

**Date** 2026-12-11 · **Gate** Phase 06 owner approval pending. Phase 07 locked.

The owner approved P06.6 and its selected **Frozen Hybrid (`adaptive_10000_minmax`)**, then authorized P06.7 under U-0071. The selection used repeat-allowed validation NDCG@10 under the predeclared CPU eligibility and tiebreak rules. Hybrid scored **0.05470609** against ALS at **0.04915671**. Validation p95 was **231.96 ms** for Hybrid and **40.66 ms** for ALS. The Hybrid load-only process used **267.91 MiB** more resident memory than ALS. Its four source scorers, normalization and history-based fusion add maintenance overhead. [Deployment decision and configuration](experiment_results.md)

## Task evidence

| Task | Verified deliverable | Evidence |
| --- | --- | --- |
| P06.1 | Bounded candidate union, normalization, support handling, deterministic ranking and fallback. | [Hybrid contract](../docs/phase06_hybrid_contract.md) · [Hybrid implementation](../src/models/hybrid.py) |
| P06.2 | Twelve validation-only hybrid trials compared with the four frozen standalone baselines. | [Hybrid validation](phase06_hybrid_validation.json) · [Standalone validation](phase05_model_comparison.json) · [Validation notebook](../notebooks/08_hybrid_recommendation.ipynb) |
| P06.3 | Independently reviewed lock for model configurations, artifact hashes, ranking protocols, cohorts and deployment selection. | [Evaluation lock](phase06_evaluation_lock.json) · [Pre-test review](phase06_freeze_review.md) |
| P06.4 | Owner-authorized test scoring for five models, two protocols and K=5, 10, 20, with November 29 and outside-burst results. | [Execution record](phase06_test_execution.md) · [Frozen aggregate](phase06_test_evaluation.json) · [Evaluation notebook](../notebooks/09_model_evaluation.ipynb) |
| P06.5 | Owner-approved report on ranking quality, coverage, cold start, fallback, latency and burst slices. | [Test analysis](phase06_test_analysis.md) · [Comparison figure](figures/phase06_test_comparison.png) |
| P06.6 | Owner approved the Frozen Hybrid candidate chosen with the original validation-only rule. | [Selection report](experiment_results.md) · [Selector](../scripts/select_deployment.py) · [Approval in U-0071](../UPDATE.md) |
| P06.7 | Frozen validation metrics and archived test reporting checked, candidate loaded and exercised, dependency and privacy checks performed, tests passed. | [Read-only verifier](../scripts/verify_phase06.py) · [Verification results below](#verification-results) |

## Verification results

All commands used the existing WSL Ubuntu CPython **3.12.9** environment. Ranking replay used one BLAS thread.

| Check | Command or scope | Result |
| --- | --- | --- |
| Targeted regression | `.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_deployment_selection.py tests/test_phase06_lock.py tests/test_locked_test_execution.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_metrics.py tests/test_model_reload.py` | Exit 0. **14 passed**, 0 failed, 0 skipped in **8.79 s**. |
| Full regression | `.venv/bin/python -B -m pytest -q -p no:cacheprovider` | Exit 0. **152 passed**, 0 failed, 0 skipped in **44.46 s**. |
| Validation replay and synthetic recommendation | `.venv/bin/python -B scripts/verify_phase06.py` | Exit 0 in **91.49 s**. All five ranking digests and complete validation protocol aggregates matched. Synthetic warm and unknown-listener recommendations passed both protocols at all three K values. |
| Archived test reporting | `.venv/bin/python -B scripts/report_phase06_test.py --check` | Exit 0. **1,620 metric values** across **270** cells and **30** archived P06.4 table rows reconciled. The report and figure matched their aggregate rendering byte-for-byte. |
| Test-input integrity | Separate SHA-256 byte check of the two frozen Parquet files | Both hashes matched the approved lock and the recorded P06.4 actuals. File contents were not parsed for this check. |

Test reproducibility here covers the frozen aggregates, cohort denominators and derived reporting. The P06.4 benchmark is the source of the measured test outcomes. No test ranking was recomputed. Validation replay loaded frozen artifacts and recomputed both protocols at K=5, 10 and 20 using the 170 approved validation queries. The synthetic smoke used the actual Hybrid and covered warm native scoring, unknown-listener popularity fallback, valid and unique catalog indices, consistent Top-K prefixes and history exclusion for novel recommendations. It emitted no recommendation IDs. [Verification code](../scripts/verify_phase06.py) · [Archived report checker](../scripts/report_phase06_test.py)

## Fingerprints and test isolation

The selected private manifest is `~/.local/share/music_recommendation/phase03/deployment-v1/manifest.json` under WSL. Its **17 referenced files** matched their recorded SHA-256 values and byte counts. The check reconstructed the approved lock, validated its **18 source and configuration fingerprints** and verified **128 installed dependency pins** against `requirements.lock`. The private storage and deployment directories are mode **0700** and the selected manifest is mode **0600**. Referenced files are owned by the WSL user locally and protected by the owner-only storage ancestor. [Read-only verifier](../scripts/verify_phase06.py) · [Frozen dependency versions](../requirements.lock)

| Frozen evidence | Verified SHA-256 |
| --- | --- |
| Evaluation lock | `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472` |
| P06.3 pre-test review | `328b768ad4ed6e37ab53cd1802749fa142997eaeb13ef0775358724d523d7737` |
| P06.4 test execution record | `c59c96543f8d6852f89bc92299cfa43069050c75113c50f0f1dfa49fb343a140` |
| P06.4 test aggregate | `0de3772bac2bf49e0fbe80d10808dd22c640193fa43696db908a1bd525e694f3` |
| P06.5 test analysis | `f124c061c1d708e43391848fb64985f0f317fbf2e6678cac5e3f4814330c31b4` |
| P06.5 comparison figure | `8c33a17f0c5f04b02a69147bd02b8347da348fa3cc368748f628d555f8335ee4` |
| P06.6 selection report | `edb088c8ac600f1d37eb6dd3ab8e3618a5690b52c66890d653922f1b49f2e5b1` |
| Frozen Hybrid validation and private model manifest | `cc44d876caef085dc9b76d013ffa3b07825656ce2a73594a7ae024569baa7570` |
| Private deployment manifest | `3aaaa923aa38c94ff1004ce6706695daf68fbcd4a130c3be1231a6cea7b6ca57` |
| Requirements lock | `430a67c426a606fc2c08d5956513de7cc841d851dd4bd0010f662a13ea9a2d8c` |
| Frozen test query input | `7b1ec4689d1fb65438c744d163c8c7f97c131baf2d3888a1cec738ec49ef2708` |
| Frozen test relevance input | `2b063c3001beff0b04dd464bb40302a04e36833bf9d5bd3a56262f68a05709b7` |

The test aggregate was read by the reporting check. The validation replay and synthetic recommendation check ran separately with a Python file-open guard against test paths. The verifier's data-loading call paths use training artifacts and frozen validation queries, with no call to the test evaluator. The integrity check read private test files only as bytes to compute hashes. No training, tuning, model change or test re-scoring occurred.

## Privacy and independent review

The scoped Phase 06 text scan covered eleven Markdown, JSON and notebook artifacts with zero host-path matches. The two saved validation notebook displays contain aggregate trial and model tables. Their HTML reproduced exactly from the pinned JSON; terminal plain-text wrapping differed. The final evaluation notebook has no saved outputs. No row-level Parquet or model array payloads are tracked in Git. Sample raw, processed and artifact paths match the repository ignore rules. The scoped scan checked shared evidence and does not clear the project's release privacy or provenance gates.

**Independent review — PASS.** The reviewer independently checked lock and evidence hashes, the 17 deployment dependencies, private permissions, dependency pins, the frozen selection rule and aggregate metric cells and denominators. A synthetic Python-open probe denied all four prohibited basenames. The reviewer traced the validation and smoke call paths and reported no confirmed P0–P3 defects. The live replay, synthetic recommendations and regressions above are builder evidence.

## Remaining risks and approval gate

- **R-005 and R-006.** The November 29 concentration and severe cold start limit generalization. Of 28,444 test listeners, 28,268 were cold. Only 162 warm listeners had eligible repeat-allowed relevance. Cold-item positives remain outside the locked training catalog. The validation population was 170 queries, with 148 eligible under repeat-allowed evaluation. Report unsupported cases, fallback and burst results alongside ranking metrics. [Test analysis](phase06_test_analysis.md) · [Risk register](../Tracking.md#7-blockers-risks-and-decisions)
- **Novel discovery.** Hybrid's 0.001587 novel validation NDCG@10 trails frozen Item-KNN at 0.006068. The selected objective was repeat-allowed ranking quality. The observed test ranking values remain descriptive. [Selection report](experiment_results.md)
- **CPU deployment cost.** The Hybrid's latency, load memory and maintenance costs remain part of the approved selection. Steady-state inference RSS, concurrent throughput and production serving latency are **unverified**. The validation and synthetic checks establish offline artifact compatibility. [Load-only results](experiment_results.md#load-only-cpu-and-memory-check)
- **R-003 and R-007.** Provenance, consent, redistribution and disclosure risks remain open. Model artifacts and row-level data stay in private storage. [Risk register](../Tracking.md#7-blockers-risks-and-decisions)

P06.7 added this report and the read-only verifier and updated the tracking and update logs. The project is at the Phase 06 owner-approval gate. Phase 07 stays locked pending explicit Phase 06 approval and separate Phase 07 authorization. [Tracking](../Tracking.md) · [Update log](../UPDATE.md)
