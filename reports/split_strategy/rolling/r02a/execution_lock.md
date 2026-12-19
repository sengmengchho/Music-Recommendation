# W1 execution lock · R02-A

**Scope: synthetic verification only. Live execution is disabled.**  
[Manifest](../../../../experiments/rolling_r02a/execution_manifest.json) SHA-256 `6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3`

The approved historical inputs remain references only. The private allowlist is empty. W1 UTC cutoffs and expected event, listener, item and pair counts are fixed in the manifest and [decision supplement](decision_supplement.md). Changing any pinned file invalidates this package. Do not patch the historical configurations or R01 files.

## Reproducible synthetic verification

From the project root on Windows, the synthetic-only command is

```powershell
& ./experiments/rolling_r02a/synthetic.ps1 -Sha256 6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3
```

The [launcher](../../../../experiments/rolling_r02a/synthetic.ps1) resolves Ubuntu's registered VHD host using Windows volume metadata. It checks free bytes and starts the isolated WSL interpreter. [Runner](../../../../experiments/rolling_r02a/runner.py) rechecks the digest, pinned sources and constants before and after the suite. It accepts only --synthetic. The synthetic fixture contains no project records. Exact artificial row and model fingerprints in [permitted.py](../../../../experiments/rolling_r02a/permitted.py) constrain the workers. Public receipts are exported separately after verification.

| Capability | Accepted descriptors | Output |
|---|---|---|
| Trusted router | Exact artificial fixture only | Disjoint W1 segments and exclusions |
| Training | Synthetic prefix only, no later segment | Local sparse representation, profiles, graph, factors and digests |
| Validation | Frozen synthetic artifact and synthetic validation | Five validation reports and denominator receipts |
| Selection | Matching validation origin, support, artifact and arm receipts | Non-overwriting validation decision |
| Synthetic C test | Separate test-only release bound to selection and artifact, artificial evaluation segment | Check reproducibility and negative access paths only |

[Worker](../../../../experiments/rolling_r02a/worker.py) runs in a fresh process, with no inherited study input except one sealed 0600 memory descriptor. Stage, grant, cutoff and bytes are bound into the expected SHA-256. Seals prohibit writing, growing or shrinking. Library startup precedes synchronized file-open restrictions. No input decoding occurs before those restrictions. Network denial is installed before numerical imports. Open, socket and fork probes must fail with EPERM. Training never receives the trusted router's original descriptor. [Supervisor](../../../../experiments/rolling_r02a/guard.py) publishes one-time receipts via exclusive temporary files and non-overwriting atomic links. Interruptions and worker failures clean up isolated temporary directories.

A synthetic HMAC ticket is checked against the manifest and an unpredictable nonce consumed with exclusive creation. A fresh synthetic C capability binds the frozen selection digest and model hash. A B-labelled grant is rejected. These keys and spent markers are intentionally ephemeral for artificial runs. No portable live authorization or real C capability exists.

## Resource contract

WSL Python 3.12.9, one CPU by affinity, one numerical worker and one thread per BLAS/OpenMP/Arrow/ALS library. Check ≥4 GiB WSL available at launch and ≥8 GiB free on WSL and Ubuntu's actual host volume, zero new global swap-out, peak process-tree RSS ≤min(2 GiB, half available at launch), private scratch ≤2 GiB, 3,600 wall seconds and 3,300 CPU seconds per run. Worker address space is additionally capped at 1,800 MiB, core dumps and regular-file writes disabled. Synthetic IPC is bounded to 4 MiB per message. The supervisor samples active intervals at ≤100 ms and uses wait4 high-water data. Any telemetry gap exceeding 100 ms is fatal. Unexpected descendants, host or resource failure, tampering or cancellation stop the sequence. No automatic retries.

See [verification](verification.md) for measured values and limitations and the [withheld B draft](r02b_authorization_draft.md) for unresolved requirements.
