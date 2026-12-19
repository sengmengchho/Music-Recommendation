# P06A.6 W3 · Final synthetic preflight

17 December 2026 · U-0117 · **Codex builder verification passed. Independent review pending. W3 blocked.**

Only synthetic work was authorized. No private file, listener history, original list, model, historical test or holdout access. No reranking, opportunity measurement on real lists, scoring, training, deployment or Git operations. The supplemental harness cannot invoke a live mode. It accepts generated fixtures only.

## Locked package

| Record | SHA-256 |
|---|---|
| [Diversity registration v1 manifest](../../configs/diversity_v1.json) | `8201d87c1bc17ce66da99960c280cf2e6ce88c209a1f464e4ca385505b4f5538` |
| [Unchanged preparation manifest](../../configs/diversity_w3_execution.json) | `c43beacab001fd663bcb3d5d7bb311fb6c2a29b72c8dba49455d65587dc3580d` |
| [Synthetic execution supplement](../../configs/diversity_w3_supplement.json) | `56ea74d545ace99dc93b29c3f9267bb0612a9df63d54a027a9e0651443652173` |
| [Synthetic receipt copy](diversity_w3_synthetic_receipt.json) | `56a02adbab74f591e8c24901f07aa718f7ff7c5b6679ab177c452d13c20b145e` |

The supplement binds the previous manifest, [supervisor](../../experiments/diversity_w3_final/supervisor.py), [statistical policy code](../../experiments/diversity_w3_final/policy.py), [tests](../../experiments/diversity_w3_final/test_preflight.py), [Windows wrapper](../../experiments/diversity_w3_final/synthetic.ps1) and [policy](diversity_w3_stability.md), plus exact synthetic input and expected aggregate fingerprints. The expected value uses separately constructed artificial pairs checked against the existing preparation estimator. This is a builder consistency check. No private hash recheck occurred. The 27 historical private input declarations remain declarations only.

## Reproduction and measured evidence

Run from the project root only for the synthetic scope, using the trusted external digest.

```powershell
powershell.exe -NoProfile -File experiments/diversity_w3_final/synthetic.ps1 -Sha256 56ea74d545ace99dc93b29c3f9267bb0612a9df63d54a027a9e0651443652173
```

Final exit 0. **30 passed, 0 failed, 0 skipped in 5.181 s**. This includes 16 supplement tests and 14 prior synthetic regression tests. Public checks matched the parent’s 198 files, 128 package versions, Python 3.12.9 and seccomp binary. The Windows wrapper resolved the actual Ubuntu ext4.vhdx hosting drive C and verified supplement pins. WSL repeated the supplement checks and ran the parent verifier. BLAS, OpenMP, Arrow and NumExpr limits were set to one. No Arrow or model workloads were used.

| Successful synthetic transaction | Observation |
|---|---:|
| Pre-receipt monitored elapsed | 136 ms |
| Supervisor plus worker high-water RSS sum | 82,059,264 bytes |
| Launch available WSL memory | 6,856,916,992 bytes |
| Applicable RSS ceiling | 2,147,483,648 bytes |
| Peak scratch through aggregate write | 118,784 bytes |
| Minimum WSL free | 1,018,456,461,312 bytes |
| Minimum host free | 26,328,788,992 bytes |
| Swap-out delta | 0 |
| Recorded samples / maximum gap | 18 / 36.590745 ms |

The receipt snapshots counters before its own creation. A final sample after receipt verification is enforced separately, outside the snapshot. Sampling is discrete. These measurements describe one artificial transaction, not a capacity claim. The protected fixture, output and grant were temporary. Only the canonical synthetic receipt was copied for review. The receipt hash binds its bytes, including the temporary grant hash and synthetic aggregate hash. Regenerated grants, timestamps and telemetry differ across runs.

## W3-PREP-02 · Synthetic integration

1. The wrapper checks the supplement digest and hosting volume. The test module verifies the parent before fixture setup. A generated nonce, directory device and inode, scope, input and supplement hashes bind the synthetic grant. A 0700 consumed directory is created exclusively before worker launch. A failed attempt consumes that grant too. A second invocation on the same fixture fails. This models single use within one protected fixture lifecycle. No durable owner-authorization store or live approval exists.
2. A single-thread parent creates a separate Linux worker session and closes inherited worker channels except the bounded output pipe. The worker sets parent-death protection and disables core dumps. Native network restrictions precede the protected input read. The pinned reader contract uses directory descriptors, no-follow, one link, owner, modes, size and digest checks. Native filesystem and process creation restrictions are applied before decoding. The worker authenticates the same buffered bytes. Numerical helper imports are resolved before file lockdown.
3. The parent enforces the existing [resource contract](diversity_w3_lock.md) before spawning, while running, at worker exit and at publication. Polling targets 5 ms sleeps and rejects measured gaps over 50 ms. If Linux drops VmHWM during exit, only a wait4 termination record within 10 ms may supply final RSS. Missing live telemetry fails closed. Worker creation of further processes is denied during decoding. The supervisor handles SIGINT and SIGTERM, terminates and reaps an active worker, removes incomplete aggregates and receipts and leaves a sanitized failure marker.
4. Output is bounded to 4 KiB and must match the pinned synthetic aggregate exactly. Private files use exclusive 0600 creation under 0700. Receipt validation checks digest, canonical serialization, grant, fixture, supplement and aggregate. Failure tests cover startup interruption, cancellation of a stalled worker with explicit reap check, crash, invalid output, malformed permissions, tampering, replay, missing telemetry, injected storage breach, excessive polling gap and a failed receipt check. Additional parent tests cover each resource ceiling and native file/socket denial.

### Builder iteration history

| Synthetic draft | Actual result | Resolution |
|---|---|---|
| First | 21 passed, 5 failures, 2 errors in 4.234 s | WSL /tmp had 3,967,750,144 bytes free. The initial resource gate stopped workers. Place new, temporary owner-only fixture directories directly on WSL home storage. No threshold changed. |
| Second | 24 passed, 3 failures, 1 error in 4.447 s | Lazy NumPy loading hit the file-open denial and short-lived workers lost VmHWM at exit. Preload numerical dependencies and use bounded wait4 accounting. |
| Third | 28 passed in 4.824 s | Added explicit startup cancellation, gap checks, parent-death handling, canonical tamper checks and a pinned result. |
| Final | 30 passed in 5.181 s | Retain the external supplement digest above. No automatic retries or real executions. |

## W3-PREP-03 · Policy disposition

The [policy](diversity_w3_stability.md) and tests distinguish the numerical bound from permission to advance. The first and last 5,000 resamples use the identical full-sample margin. Dedicated tests cover both directions of disagreement including equality at the floor, collapsed intervals, missing support, invalid draws, capped and relative margins, a zero reference, adverse differences and explicit underpowered or unverified design states. Artificial adequate-power labels exercise a branch only. No design power has been established for real listeners. A stable numerical pass alone cannot release W3.

## Independent review checklist and limitations

No OpenCode, delegated reviewer or other provider was invoked. Codex self-review is builder evidence only.

- [ ] Rehash the supplement, its parent and public dependencies from trusted anchors. Check the synthetic-only fixture binding and expected output source.
- [ ] Inspect single-use scope, cancellation races, parent loss, native restrictions, descriptor handling, cleanup and the distinction between temporary fixtures and durable authorization.
- [ ] Inspect resource sampling and termination evidence, including final-sample scope and exit accounting. Review independent output verification and privacy suppression before any real use.
- [ ] Review split-half and collapsed-interval branches, margins, predeclared prospective power requirements and treatment of sparse discordance. Require owner agreement before real access.
- [ ] Review any later owner-bound live supplement separately. No positional archive or actual original-route output is authorized or verified. Both relevance safeguards and both opportunity checks remain unverified.

[Separate owner decision request](diversity_w3_final_authorization_request.md). Frozen Hybrid remains at 256-head min-max. No phase advancement.
