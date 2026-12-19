# D02-E01 remediation · Private evidence and diagnosis

15 December 2026 · Preparation only

The owner accepted the pre-launch stop. The previous runner retained statistical summaries and irreversible digests but omitted the listener-level inputs required for independent inference. The single live comparison remains unused. The earlier authorization applies only to the original digest. No launch approval record was created.

## Manifest difference

[Corrected execution manifest](../../configs/novel_discovery_d02_e01_execution.json) SHA-256 `e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09`.

The [archived D02 manifest](../../configs/novel_discovery_d02_execution.json) remains in its original location with SHA-256 `4bc01baa42ecf9cab20f9ae42a5b38e2ddb004b838f66759d7e0e20ab60eeee7`. Its 168 entries are a byte-identical subset by file digest. The [D01 manifest](../../configs/novel_discovery_d01_execution.json) retains SHA-256 `c53e547197ab8ee03ba32121191d40103ebf86726f4477346e56f59793d67ab3`. D01/D02 code and historical reviews stay archived in place. All 27 private input pins, the reference ranking and head hashes, cohort denominators, interpreter and syscall library pins are identical. No original entry was removed or replaced.

| Eight additional pins, total 176 | Purpose |
|---|---|
| [Original D02 execution manifest](../../configs/novel_discovery_d02_execution.json) | Establish ancestry and verify original files and anchors |
| [Corrected runner](../../experiments/discovery_e01/runner.py) | Bind the new gate and directory, package private statistics, verify permissions and return the saved SHA-256 |
| [Launcher](../../experiments/discovery_e01/launch.ps1) | Route the Windows wrapper to the corrected module |
| [Comparison](../../experiments/discovery_e01/comparison.py) | Accumulate source reach before releasing heads and check fresh 512 attribution equality |
| [Evidence](../../experiments/discovery_e01/evidence.py) | Build private sufficient statistics, source counts and movement summaries |
| [Evidence verifier](../../experiments/discovery_e01/verify.py) | Independently reproduce inference with standard library and pinned NumPy, verify support, metrics, digests and decisions |
| [Public projection](../../experiments/discovery_e01/public.py) | Export only checked aggregate results after verification |
| [Synthetic tests](../../experiments/discovery_e01/test_evidence.py) | Test integrity, precision, private storage, public projection, diagnostic counts, cleanup and isolated reproduction |

The remediation report, verification record and independent review document the correction, tests and remaining limitations. The updated live request replaces the old approval target. Tracking.md records the current gate and UPDATE.md appends U-0109. These six documents are outside the executable file set. The [registered protocol](novel_discovery_experiment_registry.md) is pinned. The original source retrieval, adaptive 10,000 threshold, min-max and RRF60 rules, five arms and quality gates are inherited. The closed H02–H04 family remains separate.

## Private evidence contract

A live run would publish evidence.json only in the new owner-only WSL directory p06a5-d02-e01-v1, with directory 0700 and file 0600. Bind the returned SHA-256 to the execution anchor outside that file in the run record. A digest detects tampering only when the expected value comes from a trusted record. The old approval path cannot unlock this runner.

Each listener receives a fresh random 128-bit opaque token shared across protocols in that run. Ordered rows retain position, eligibility, unique eligible pair denominator, short/long training stratum or cold status, and all five arms’ NDCG, hit indicator and recall at ten. Both reference differences are retained for each metric. Unsupported scores and differences are null. The payload omits source identities, reverse mappings, history contents, item lists and listening records. Separate per-protocol content hashes bind ordered rows. Each arm also retains pairing, item-order and native/fallback boundary fingerprints. JSON numbers preserve binary64 round trips. The verifier checks exact subtraction and aggregate identity.

The independent utility checks owner permissions, the externally supplied evidence and execution hashes and the archived anchors. It rebuilds warm eligible means, relative and absolute effects, paired CIs, NI, permutation p-values, Holm, practical criteria and final decisions. It uses the registered seed 42, long then short stratum order, 10,000 bootstrap draws in batches of 1,000 and 100,000 paired sign flips in batches of 2,000 with add-one correction. Both comparisons must pass. The utility reads the retained file and pinned public dependencies only. It does not reconstruct rankings from SHA-256 digests. Actual private recomputation requires separate authorization.

## Diagnostic interpretation

At 256 and 512, count each eligible pair once as absent, exclusive or shared. Union = exclusive + shared. Per-source shared counts overlap. They must not be summed as distinct pairs. Positive-fusion reach, native and independent fill hits remain available by arm, protocol and cohort. Standalone Item-KNN ranks the eligible catalog directly. Its truncated source-head readout describes the KNN contribution to Hybrid retrieval. Movement is relative to each of Frozen, Item-KNN, H02 and H03 at 5/10/20. Entries and exits cross the cutoff. Up, down and same-position counts apply only to retained relevant items. H02 and H03 are descriptive.

Verified-buffer input controls and native isolation remain in force. Limits remain one worker and one numerical/Arrow thread, 900 seconds, RSS ≤ min(2 GiB, half available memory at launch), 1 GiB scratch, ≥8 GiB free on each backing volume and zero swap-out increase. Live resource use, actual paired support, historical 512 head identity and independent holdout performance are unverified. Historical H02 head equality is an accepted limitation. Future within-run parity remains mandatory.

[Verification](novel_discovery_d02_e01_verification.md) · [Independent review](novel_discovery_d02_e01_review.md) · [New owner decision](novel_discovery_d02_live_authorization_request.md)
