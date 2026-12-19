# D02 safeguard verification

15 December 2026 · Builder evidence · WSL Ubuntu CPython 3.12.9

## Isolation and resource controls

[Linux input code](../../experiments/discovery_d02/isolation.py) walks canonical absolute paths from the root using directory descriptors and O_NOFOLLOW. It requires a registered relative path, approved suffix, single-link regular file, expected owner, no group/other writes and matching device, inode, size, ctime and mtime before and after SHA-256. It rejects traversal, redirects and historical-test names. [Readers](../../experiments/discovery_d02/inputs.py) receive the exact verified snapshot bytes via single-use memory buffers. A pathname replacement after verification cannot redirect the decoder. The hash-only preparation check passed all 27 inputs with no bytes retained. An authorized worker would retain only 16 buffers until consumed.

Linux libseccomp synchronizes the worker's filters across threads. Socket creation, connection, sends and io_uring are blocked before input verification. After verification, the worker blocks new file opens, directory enumeration, process creation and other selected operations before decoding. Missing filter support aborts. The worker runs with closed inherited descriptors except standard streams. This is a targeted syscall filter. It trusts the existing Python environment, reviewed loader, kernel and supervisor. It does not attest the full host or prevent a privileged local operator from replacing the workflow. The process can still use inherited descriptors and inspect some metadata. The synthetic tests exercised actual PyArrow file and dataset calls.

The launcher obtains Windows free bytes from the VHDX volume. The supervisor also checks the corresponding mounted drive and WSL free space before and during work. It samples roughly every 50 ms, sums process high-water RSS conservatively, tracks actual allocated and logical scratch bytes, checks system swap-out and kills the worker process group on a breach. The single worker has a 1 GiB per-file cap and its numerical pools are set to one. The comparison limits are 900 seconds, RSS ≤ min(2 GiB, half launch available memory), scratch ≤1 GiB, both volumes ≥8 GiB free and zero new swap-out. Sampling cannot preempt every transient allocation. The supervisor removes incomplete output and reaps the worker. An existing run directory blocks automatic reuse.

Only the private 0700 run directory may receive the 0600 evidence file. The supervisor publishes it there after successful worker completion. Private evidence includes separate pairing, ordered-item and native-boundary hashes per arm and protocol, four reference fingerprints, prospective head/union proofs and aggregate statistics. No row-level private data belongs in the public reports.

## Executed checks

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short experiments/discovery_d02/test_runner.py tests/test_novel_discovery_d01.py tests/test_hybrid_h01.py tests/test_hybrid_h02.py tests/test_hybrid_h03.py tests/test_hybrid_h04.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_metrics.py
```

Initial run returned 60 passes and one failure. The cleanup fixture used a temporary filesystem smaller than 8 GiB and the real capacity guard stopped before spawning. The corrected fixture simulates sufficient free space, then forces a scratch breach after spawning. The final run exited 0 with **61 passed, zero failed, zero skipped in 41.79 s**. The live floor stayed fixed.

| Synthetic check | Result |
|---|---|
| Authorized memory-buffer Parquet, incorrect hash, renamed input, symlink, traversal, unapproved type, directory, mid-read swap and replacement after verification | Passed |
| Isolated native PyArrow direct open, dataset directory scan, Python open, directory listing and socket creation | All denied |
| Exact identities, reversed and missing relevance spans, duplicate listeners, distinct unknown listeners and invalid cutoff | Passed |
| Five artificial arms, four separate reference hash mutations, denominator drift, 256 union mismatch, 512 head drift and native-boundary-only mutation | Passed |
| Per-arm protocol hashes, Holm arithmetic, both practical and NI gates, tied scores and history boundaries | Passed |
| Time, memory, swap, both free-space floors, scratch measurement, process-group termination and child reaping | Passed |

A supplemental restricted subprocess decoded synthetic NPZ, NPY and batched Arrow data and exercised the paired estimator. The actual launch wrapper verified 168 project entries and the 27-entry allowlist in public-only mode. Independent Windows Get-FileHash computation by the builder matched all 168 file digests. WSL matched D01's entire subset, interpreter, lock and libseccomp. Live model compatibility under the filter, actual parity, peak memory and throughput remain unverified. [Test source](../../experiments/discovery_d02/test_runner.py) · [Review](novel_discovery_d02_preflight_review.md)
