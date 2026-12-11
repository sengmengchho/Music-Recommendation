# P06.6 deployment model selection

**Date** 2026-12-11 · **Status** Candidate selected and verified. Owner approval pending.

## Decision and CPU eligibility

**Frozen Hybrid (`adaptive_10000_minmax`) is the deployment candidate.** The owner approved P06.5 and separately authorized this selection in U-0069. The selection follows the [approved evaluation lock](phase06_evaluation_lock.json). Among verified CPU models, maximize repeat-allowed validation NDCG@10, break ties using lower recorded validation p95 latency for both protocols, then use the frozen candidate order of Popularity, Content-based, Item-KNN, ALS and Hybrid. All five were eligible and the top score was unique. The rule was applied and the private manifest published before reading the test aggregate for this report.

The project requires CPU-first operation, sparse or bounded processing and measured resources. The four standalone candidates were verified on the existing WSL CPU path, including CPU Implicit ALS (`als.use_gpu: false`). The selected Hybrid was verified with a live WSL CPU replay using those same sources, one BLAS thread and a bounded candidate union. The project specifies no numerical deployment latency cap. The recorded p95 is the rule's tiebreaker. The decision uses the existing project requirements in [AGENTS.md](../AGENTS.md), [Plan.md](../Plan.md#9-phase-06--hybrid-recommendation-and-final-evaluation), [Phase 05 completion](phase05_completion_report.md), [ALS configuration](../configs/models.yaml) and [Phase 06 freeze review](phase06_freeze_review.md).

## Validation comparison

| Frozen candidate | Repeat-allowed NDCG@10 | Novel NDCG@10 | p95 scoring both protocols (ms) | Model payload (MiB) | Runtime dependencies and scoring |
| --- | ---: | ---: | ---: | ---: | --- |
| Popularity | 0.00787392 | 0.00395891 | 235.04 | 15.67 | Global scores and fallback order |
| Content-based | 0.03433651 | 0.00063738 | 61.67 | 22.05 | Listener profiles, sparse item vectors and shared popularity fallback |
| Item-KNN | 0.03516375 | **0.00606805** | **14.48** | 3.06 | Bounded sparse neighbors, training interactions and shared fallback |
| Implicit ALS | 0.04915671 | 0.00145916 | 40.66 | 167.15 | Memory-mapped factors, training history and shared fallback |
| **Frozen Hybrid** | **0.05470609** | 0.00158690 | 231.96 | 207.93 | All four sources, bounded retrieval, normalization, history-based fusion and shared fallback |

NDCG@10 measures the ranked placement of binary relevant items, normalized by the ideal ordering. Repeat-allowed validation had 148 eligible queries (134 warm, 14 cold) out of 170. Novel validation had 123 eligible queries (109 warm, 14 cold). Model payload sizes are sums of stored model arrays. Hybrid includes the payloads of all four components once. Shared feature inputs and manifests are outside this column. These sizes describe disk footprint. The reported p95 is the recorded single-query CPU benchmark for both protocols together, including retrieval. [Standalone validation](phase05_model_comparison.json) · [Hybrid validation](phase06_hybrid_validation.json) · [Metric and latency definitions](phase06_evaluation_lock.json)

## Hybrid versus ALS

Hybrid gained **0.00554938 repeat-allowed validation NDCG@10** over ALS (**11.29% relative**) with a **5.71×** validation p95 (**231.96 ms vs 40.66 ms**). Item-KNN had the best novel validation NDCG@10 and lowest recorded p95. The selected objective gives priority to repeat-allowed ranking quality.

ALS uses one factor scorer with a shared fallback. Hybrid keeps ALS and adds three source scorers, up to 256 candidates per source per protocol, a union bounded by 1,024 indices, min-max normalization and two weight profiles based on frozen training history. Its additional sparse feature arrays and model dependencies add startup, memory and maintenance costs. ALS uses 32 factors, regularization 0.05, eight iterations, confidence scale 40 with estimator alpha 1.0, and seed 42, as frozen in the lock. [Hybrid contract](../docs/phase06_hybrid_contract.md) · [Frozen configurations and scores](phase06_evaluation_lock.json)

### Load-only CPU and memory check

Each candidate was loaded in a fresh WSL Ubuntu CPython 3.12.9 process with one BLAS thread. The check loaded the frozen training play-count CSR and ranking policy in both processes, then the ALS model or the four source models and locked fusion object. It recorded `VmRSS` from `/proc/self/status` before loading and while retaining the objects, plus process peak RSS from `getrusage`. It ran no queries and opened no test files.

| Candidate | Before load (KiB) | Loaded RSS (KiB) | Load-only peak RSS (KiB) | Observed load and checks (s) |
| --- | ---: | ---: | ---: | ---: |
| Implicit ALS | 128,376 | 365,560 | 394,584 | 1.400 |
| Frozen Hybrid | 129,096 | 639,896 | 663,664 | 12.428 |

The loaded Hybrid process used **267.91 MiB more RSS** than the ALS process in this check. ALS factor pages are memory-mapped and can page in during scoring. Load times include the checks performed by each loader and depend on filesystem caching. Steady-state per-model inference RSS, concurrent throughput and serving latency are **NOT VERIFIED**. [ALS loader](../src/models/als.py) · [Hybrid source loader](../src/evaluation/hybrid_validation.py) · [Shared ranking policy loader](../scripts/train_models.py)

## Final test evidence (descriptive)

| Frozen candidate | Repeat-allowed NDCG@10 | Novel NDCG@10 | Warm p95 for both protocols (ms) |
| --- | ---: | ---: | ---: |
| Popularity | 0.00147766 | 0.00145976 | 181.49 |
| Content-based | 0.00201836 | 0.00155600 | 59.08 |
| Item-KNN | 0.00184524 | 0.00156575 | 11.23 |
| Implicit ALS | 0.00188747 | 0.00152744 | 34.07 |
| Frozen Hybrid | 0.00214699 | 0.00158014 | 278.79 |

The Hybrid's repeat-allowed warm NDCG@10 was 0.06814 versus 0.04270 for ALS on 162 eligible warm listeners. All five shared cold repeat-allowed NDCG@10 of 0.00147 on 15,719 eligible cold listeners. Cold listeners represented 28,268 of 28,444 test queries (99.38%), and cold items remained outside the frozen catalog. Unsupported queries, limited catalog coverage and the small warm cohort constrain interpretation. The approved test analysis contains all K values, cohort and burst results, fallback, coverage and the initial versus cached cold-latency distinction. These observations were excluded from selection. [Frozen test aggregate](phase06_test_evaluation.json) · [Test execution record](phase06_test_execution.md) · [P06.5 analysis](phase06_test_analysis.md)

## Frozen configuration and private deployment bundle

- **Bundle** `~/.local/share/music_recommendation/phase03/deployment-v1/manifest.json` in WSL. It is a versioned manifest referencing the existing frozen payloads, so no data or model files were copied. The directory is owner-only (0700) and the manifest is owner-only (0600).
- **Selected parameters** Seed 42, min-max normalization, 256 candidates per source, and frozen popularity fallback. In the lock's order of Popularity, Content-based, Item-KNN and ALS, use `[0.10, 0.40, 0.10, 0.40]` for training histories of at most 10,000 items and `[0.10, 0.20, 0.40, 0.30]` for longer histories. This preserves the approved repeat and novel policies. [Frozen configuration](phase06_evaluation_lock.json)
- **Deployment manifest SHA-256** `3aaaa923aa38c94ff1004ce6706695daf68fbcd4a130c3be1231a6cea7b6ca57`. It records the selected configuration, runtime feature dependencies, source and configuration hashes, and all four component manifests and payload hashes.
- **Evaluation lock SHA-256** `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472`. **Frozen Hybrid manifest SHA-256** `cc44d876caef085dc9b76d013ffa3b07825656ce2a73594a7ae024569baa7570`. **Frozen standalone index SHA-256** `801eef7f0c65c3c9d87d3151409ca4e0d862b3139aff1791bc4f772271275fc8`. See the lock's `standalone_manifests_sha256` and `standalone_payload_sha256` for the complete component digests. [Evaluation lock](phase06_evaluation_lock.json)

## Verification and approval gate

- From the WSL project root, `.venv/bin/python -B scripts/select_deployment.py` published the private manifest. A second run with `--verify` reconstructed the evaluation lock and candidate record from frozen inputs and matched the published manifest. A Python file-open guard also rejected attempted access to test inputs or the test aggregate during verification. [Selector](../scripts/select_deployment.py)
- The existing WSL Python 3.12.9 environment passed **6 targeted tests** in **7.41 seconds** (0 failed, 0 skipped) using `.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_deployment_selection.py tests/test_phase06_lock.py`. It covered the ranking and tie rules, CPU eligibility handling and the existing lock test. This was a targeted check for P06.6. [Selection tests](../tests/test_deployment_selection.py) · [Lock test](../tests/test_phase06_lock.py)
- The P06.4 test aggregate SHA-256 remained `0de3772bac2bf49e0fbe80d10808dd22c640193fa43696db908a1bd525e694f3`. No training, scoring, tuning or changes to frozen configurations or artifacts occurred. [P06.4 evidence](phase06_test_execution.md)
- Owner review of P06.6 is pending. P06.7 remains gated. [Tracking](../Tracking.md) · [Update log](../UPDATE.md)
