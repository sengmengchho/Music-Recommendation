# D01 technical preflight

15 December 2026 · Synthetic and hash-only checks passed. D02 remains locked.

The [preflight](../../scripts/novel_discovery_d01.py) verifies the externally supplied manifest anchor, recomputes the expected path set and checks every digest before importing project helpers. Both missing and changed pins fail closed. Project root, SHA-256 and JSON-loading helpers are explicitly covered. The manifest includes the current complete Python trees under src, scripts and tests. Interpreter binary and lock hashes plus all installed lock versions are checked. This scope does not attest every operating system or third-party binary. [Registry and pins](novel_discovery_experiment_registry.md)

Ubuntu WSL, existing Python 3.12.9. OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS set to one. The preflight enforces single-thread Arrow and numerical pools. Windows resolved Ubuntu's registered ext4.vhdx hosting volume with Get-Volume. Hash-only command exited 0.

```sh
.venv/bin/python -B -m scripts.novel_discovery_d01 --manifest-sha c53e547197ab8ee03ba32121191d40103ebf86726f4477346e56f59793d67ab3 --host-free-bytes 32383197184
```

Recompute free bytes at launch. Verified 159 project paths, 128 locked dependencies, 27 private files including the deployment manifest and its 17 dependencies. Available memory 7,334,064,128 bytes, effective cap 2 GiB, peak 122,650,624 bytes. Windows free 32,383,197,184 bytes, WSL free 1,018,461,802,496 bytes, zero new swap-out. The preflight only hashes inputs and reads manifests. No production scorer runs.

## Synthetic and regression evidence

WSL pytest.main with -q -p no:cacheprovider, private temporary basetemp and one-thread limits ran test_novel_discovery_d01, test_hybrid_h01 through test_hybrid_h04, test_hybrid_contract, test_hybrid_validation and test_model_metrics. **49 passed, zero failed or skipped in 4.41 s, exit 0.** Peak RSS 136,159,232 bytes. Temporary files measured 541 bytes at completion, zero new swap-out. Pytest used the preflight host-space reading and an end-of-suite budget check. These measurements do not establish live D02 capacity.

[Tests](../../tests/test_novel_discovery_d01.py) exercise masked nested prefixes, stable ties, RRF arithmetic, original history boundaries, missing sources, empty-history fallback, digest separation, pairing mismatches, manifest omissions and mutations, forbidden historical filenames and resource limits. [Synthetic module](../../src/evaluation/novel_discovery.py)

A separate synthetic storage check retained only six domain-separated hashes for one artificial listener. Private WSL directory p06a5-d01-synthetic-v1 is 0700 and digests.json is 0600, 541 bytes, SHA-256 `71789c18d7454fd1bdebef2fae9a37ef24fa96a8e5051345a131cbf6bd13c565`. No actual listener identities or rankings were retained. Keep verification evidence owner-only through review. Use new exclusive directories for future authorized work. [Review](novel_discovery_d01_review.md)
