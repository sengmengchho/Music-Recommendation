# D02-E01 synthetic verification

15 December 2026 · WSL Ubuntu Python 3.12.9 · Synthetic fixtures and public fingerprint verification only.

**Final run exited 0 with 56 passed, 0 failed, 0 skipped, 4 deselected in 36.65 s.** The four exclusions avoid prior whole-arm scoring tests and a synthetic ranker invocation. The E01 tests consume artificial rank lists directly. Earlier iteration passed 52 checks in 36.43 s. The final suite adds missing head and ranking digest rejection, a clean-process verifier and an owner-only supervisor round trip.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short experiments/discovery_e01/test_evidence.py experiments/discovery_d02/test_runner.py tests/test_novel_discovery_d01.py tests/test_hybrid_h02.py tests/test_hybrid_h03.py tests/test_hybrid_h04.py tests/test_model_metrics.py -k 'not five_synthetic_arms and not fail_closed_before_candidate and not retrieval_drift and not rrf_missing_and_fallback'
```

| Builder check | Observed result |
|---|---|
| Synthetic save, exclusive write, reload, recompute | Exact equality with the original statistical summaries and both preliminary decisions, including full-precision scores and differences. The supervisor returned the saved SHA-256. |
| Evidence-only process | Recomputed both comparisons in a separate interpreter without importing models, feature loaders or PyArrow. |
| Integrity | Rejected missing, duplicated, reordered or reclassified records, altered settings or differences, incomplete arm and digest records, changed bytes, permissive file mode and forged quality outcome. |
| Diagnostics | Synthetic novel fixture counted 515 eligible pairs, 103 absent, 206 exclusive and 206 shared. Union reached 412 and positive fusion reached 309. Independent fill produced 103 hits at K=20. Every comparison and cutoff matched expected movement categories. |
| Privacy | Raw fixture identities were absent from serialization. Public projection excluded all opaque tokens, rejected injected private fields, and excluded proof objects. No listener records were submitted for review. |
| Isolation and cleanup | Synthetic native-reader blocking, path and descriptor tests passed. A simulated scratch breach terminated and reaped the worker and removed incomplete output. Successful publication used a 0700 directory and 0600 evidence file. |
| Anchors | Public-only launcher passed. WSL and PowerShell Get-FileHash each matched 176 files. All 168 original entries match. The corrected manifest preserves the 27 private fingerprint strings and reference anchors. No private input reads were required for remediation. |

The corrected manifest SHA-256 is `e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09`. [Synthetic checks](../../experiments/discovery_e01/test_evidence.py) · [Execution manifest](../../configs/novel_discovery_d02_e01_execution.json)

The synthetic file and worker-output fixtures were temporary. Runtime parity, real-data inference, independent reconstruction of actual private evidence and live capacity are pending separate authorization.
