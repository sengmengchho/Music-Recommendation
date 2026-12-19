# P06A.5 D02 runner preflight

15 December 2026 · Preparation only · Owner accepted D01 and the historical H02 head-level limitation.

## Execution boundary

[Windows launcher](../../experiments/discovery_d02/launch.ps1) resolves Ubuntu's registered VHDX to its actual Windows hosting volume and fails if it cannot obtain a drive or 8 GiB free. [Supervisor](../../experiments/discovery_d02/runner.py) verifies public dependencies by default. The live path requires a separate explicit owner decision bound to the exact execution digest. No launch approval file was created. An exclusive run directory prevents automatically repeating a launch. The local gate is a workflow control, not a cryptographic owner signature.

[Separate D02 execution manifest](../../configs/novel_discovery_d02_execution.json) SHA-256 `4bc01baa42ecf9cab20f9ae42a5b38e2ddb004b838f66759d7e0e20ab60eeee7`. Original D01 execution SHA-256 `c53e547197ab8ee03ba32121191d40103ebf86726f4477346e56f59793d67ab3`. The 159 D01 project pins are preserved. D02 covers all 168 project files, the Python binary, libseccomp, requirements.lock, frozen inputs, inherited code, accepted protocol and registry, launcher, coordinator, statistical implementation, tests and all three shared helpers. Both Windows Get-FileHash and the WSL verifier matched every public entry. The 27 private file pins match the registered D01 list. Metadata checks covered all 27 paths. A separate hash-only D02 check matched all 27 private files through verified descriptors, with zero retained payloads. Repeat verification is compulsory at launch. No live validation rows were decoded. The Linux kernel and transitive native system libraries are outside the file-level manifest.

Public-only reproduction from project root in PowerShell

```powershell
./experiments/discovery_d02/launch.ps1 -ManifestSha 4bc01baa42ecf9cab20f9ae42a5b38e2ddb004b838f66759d7e0e20ab60eeee7
```

## Gate order

1. Check authorization and manifest coverage. Verify platform, dependency versions, available memory, storage, swap-out and one-worker limits. Require [isolated input verification](novel_discovery_d02_safeguard_verification.md) before decoding.
2. Validate the pinned training split hash and UTC boundaries 2026-11-03 and 2026-11-17 at midnight, training-derived histories, mapping and query spans, identities, prior-pair flags and binary relevance. Retain unsupported queries. Distinct cold users keep their separate private identities at model index −1. Reject duplicate and missing keys, history differences or population drift.
3. Use the [coordinator](../../experiments/discovery_d02/comparison.py) to verify all four original ranking digests over query and protocol order, list lengths, native counts and ordered indices at 20. The shorter cutoffs are prefixes. Require archived 256 head and union digests for both protocols and exact nested 256/512 prefixes. Verify each reference's archived all, warm and cold denominators. Warm repeat requires 134 eligible listeners and 24,595 positives. Warm novel requires 109 and 3,561. Exact listener and relevance pairing also applies before inference.
4. Only after all reference gates, retrieve the candidate's 512 heads afresh and require equality with H02's within-run 512 heads and raw unions. Historical H02 512 head equality remains unverified by owner disposition. Record fresh hashes, with no attempt to reconstruct missing historical evidence.
5. Use original adaptive weights with threshold 10,000 and 61/(60 + one-based rank) at 512 heads. The [registered discovery family](novel_discovery_experiment_registry.md) requires both warm novel NDCG@10 comparisons against Frozen and standalone Item-KNN. H02 and H03 are descriptive. H04 is excluded. H02–H04 Holm stays closed.

## Inference and handoff

Use ≥100 paired eligible listeners and ≥100 unique positive pairs per protocol, 10,000 stratified paired bootstrap replicates and 100,000 paired sign flips with seed 42 and add-one correction. Compare unrounded gains to max(0.0005, 5% of reference). Require positive two-sided 95% lower endpoint, two-test Holm ≤0.05, higher Hit Rate@10 and Recall@10 and both one-sided 95% non-inferiority bounds against each primary reference. Floors are minus the smaller of 5% of reference or 0.002 repeat / 0.001 novel. Publish 5/10/20 results and flag adverse exposure, artist-credit diversity, coverage and fallback changes for owner review. Keep raw and positive-fusion reach separate. Item-KNN ranks the eligible catalog directly. Its head diagnostic uses the KNN source prefix.

Sparse hits, repeated validation use and post-selection bias limit interpretation. Independent holdout performance remains unverified. All live parity, measured resource compliance, ranking performance and inferential outcomes remain pending. [Review](novel_discovery_d02_preflight_review.md) · [Owner request](novel_discovery_d02_live_authorization_request.md)
