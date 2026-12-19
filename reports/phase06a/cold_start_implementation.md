# P06A.3 Stage A cold-start implementation

Implemented separate experimental routes for frozen popularity fallback, sparse Item-KNN and content track seeds, bounded content artist seeds, binary 1/3/5-listen prefixes and adaptive Hybrid. The separate adapter loads approved item features, neighbors and popularity artifacts and checks frozen manifest lineage. ALS is still an approved reference scorer for fitted warm users. The experimental cold-start API has no fitted-user input and supplies an empty ALS head. The frozen deployment and normal model entry points were not modified.

Cold requests take timestamped canonical recording keys and an optional whole display credit. No new aliases are learned. The caller provides trusted pre-query observations with UTC epoch seconds and obtains provenance from the applicable approved intake. The adapter rejects a request before the fitted cutoff and rejects observations at or after query time. Earliest known distinct history items supply the prefix. Repeated seeds are collapsed, unknown indices are filtered and novel rankings mask supplied known recordings. A normalized artist name that points to distinct display credits is ambiguous. Joined credits are left intact. At most 32 ascending-index recordings contribute to a resolved artist centroid; the credit lookup scans the private projected catalog in batches, so its runtime remains unmeasured and may be material.

The scorer uses sparse CSR row grouping with catalog-sized score vectors and at most 256 indices per source head. Hybrid normalizes only the bounded heads and renormalizes weights for available sources using the existing fusion contract. If there is no usable personalized evidence, the ranking uses approved popularity fill. The result exposes known prefix size, unknown key count, artist resolution, source sizes, weights, native count and fallback count. Native Hybrid positions may include the weighted popularity head. Fallback positions are only those appended by the shared ranking policy.

## Verification evidence

Environment was existing WSL Ubuntu CPython 3.12.9 with one BLAS/OpenMP thread on the final runs. Synthetic requests contained fixture keys only.

| Check | Passed | Failed | Skipped | Time | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Experimental synthetic suite | 27 | 0 | 0 | 8.23 s | 0 |
| Relevant existing regression | 13 | 0 | 0 | 16.29 s | 0 |

The commands are relative to the repository root in WSL.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_cold_start.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_model_contracts.py tests/test_model_content.py tests/test_model_item_knn.py tests/test_model_popularity.py tests/test_model_als.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_preprocessing_identity.py tests/test_feature_evaluation.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m scripts.cold_start_feasibility
```

The tests cover unknown IDs including non-ASCII input, ambiguous artists, repeated recordings, deterministic ties, repeat/novel masks, cold fallback and fill positions, unavailable sources, future/equal timestamp rejection, bounded heads, sparse inputs and deterministic donor fold/prefix helpers. The load-only Stage A smoke check found the approved 1,369,130 × 50,000 sparse item vectors, 49,876 × 49,876 sparse KNN graph and 256 head limit. It generated no rankings. Stage B measured support only. An initial Stage B attempt stopped before opening either event partition because it read the wrong cutoff manifest key. The final implementation uses the approved config cutoff helper and the successful counts are reported separately. No full phase-boundary regression was run for this intermediate stage. The read-only Phase 06 environment and deployment check matched all 128 dependency pins and verified the deployment manifest and all 17 referenced files under the existing test-file guard.

[Scorer](../../src/models/cold_start.py) · [Frozen loader](../../src/models/cold_start_bundle.py) · [Config](../../configs/cold_start_experiment.yaml) · [Synthetic fixtures](../../tests/test_cold_start.py) · [Stage B findings](cold_start_donor_fold_feasibility.md) · [Stage C gate](cold_start_stage_c_authorization_request.md)

## Pending decisions

This stage establishes route behavior on fixtures and confirms sparse artifacts can load. It does not establish improvements on validation, effectiveness for genuine cold users, unknown-recording retrieval, latency, throughput, serving memory or production readiness. Artist seeds need a real authorized source and the current display credit mapping cannot disambiguate same-spelling artists. Stage C fitting and ranking evaluation remain gated.

## Independent read-only review

OpenCode (`opencode/deepseek-v4.1-flash-free`) returned **PASS WITH WARNINGS**, with no P0/P1 findings. It reviewed source, contracts, synthetic fixtures and aggregate evidence only. It did not run tests or access private datasets. Runtime counts and timings are builder evidence. Its inspection captured the initial 27-test pass in 9.02 s. The final builder rerun includes non-ASCII unknown keys and passed the same 27 tests in 8.23 s.

| Finding | Priority | Disposition |
| --- | --- | --- |
| P06A3-D01 | P2 | Closed for this handoff. OpenCode inspected the ledgers before U-0094. U-0094 and the refreshed Tracking.md reconcile owner authorization, test evidence and the Stage C gate. |
| P06A3-D02 | P2 | Open before any later seeded evaluation. The scorer rejects observations at or after query time. The validation harness must additionally enforce the registered query cutoff and independently verify pre-query provenance. Stage B used the registered validation start, and Stage A used fixtures only. |
| P06A3-D03 | P2 | Open before any later artist-seed evaluation. Measure the full projected catalog scan or verify a bounded credit index and recheck resource ceilings. |
| P06A3-D04 | P3 | Open. Verify ascending catalog item order before applying the artist cap. |
| P06A3-D05 | P3 | Open. Cross-check configured prefixes, ranking cutoffs and support floors in a later evaluation harness. |
| P06A3-D06 | P3 | Open. Report a descriptive config error if the registered reference trial is missing. |

The reviewer found no confirmed A/B technical failure. The remaining warnings stay visible for owner review. Stage C remains gated by the support floor as well as the applicable provenance and performance checks.
