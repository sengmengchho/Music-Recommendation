# R02-A.2.1 | P1-01 startup isolation

19 December 2026 · Codex builder verification · Synthetic only

## Scope and trust boundary

The [earlier review](../r02a/independent_review.md) stopped because the supervisor could open host files before checking the lock. The old launcher still has that limitation. Keep it for provenance only. Use the versioned [PowerShell wrapper](../../../../experiments/rolling_r02a_2_1/isolated.ps1) from the project root for isolated synthetic checks. The wrapper never calls the original PowerShell launcher.

**Remediation SHA-256** `5b55c75171fae684778a5f6d754db9ad10c57ee836690d07ae059ce79a3bc965` over the exact bytes of [remediation.sha256](../../../../experiments/rolling_r02a_2_1/remediation.sha256). The eight entries bind both launchers, probe, startup sentinel, network filter, public file list, Bubblewrap and the Python binary. The 87 entries in [public.sha256](../../../../experiments/rolling_r02a_2_1/public.sha256) are the old manifest and its 86 public pins. A digest must come from a trusted record. It supplies no owner authorization.

1. PowerShell checks the manifest and shell launcher, resolves Ubuntu's backing volume and creates a fresh empty directory on that volume for free-space telemetry. WSL starts a clean noninteractive Bash process. No Python supervisor runs on the host.
2. [isolate.sh](../../../../experiments/rolling_r02a_2_1/isolate.sh) checks the pins, copies just the listed public files with their relative layout into owner-only WSL staging, rejects redirected public paths and rechecks staged bytes. The private canary is a harmless text file with a .parquet suffix in a sibling directory, verified readable outside and omitted from all mounts.
3. Bubblewrap 0.11.1 on WSL Ubuntu x86-64 creates a fresh filesystem with private user, PID, network, IPC and UTS namespaces, drops capabilities, disables nested user namespaces and installs seccomp **before exec of Python**. It supplies a new session, parent-death handling, a minimal environment, null stdin, namespace proc and device mounts. The checkout, home, WSL interop environment, host data directories and host drives are absent. Only the empty telemetry directory appears at the expected drive mountpoint.
4. Read-only mounts include the staged project, probes, interpreter and its library tree, x86-64 system libraries and loader, plus the existing environment's site-packages at /deps. A temporary interpreter layout selects the same pinned 3.12.9 executable. No environment rebuild or package change. /var/tmp is a fresh 0700 scratch bind and /tmp points there. The launcher checks for empty scratch and removes its unique staging tree on normal shell exit, including handled failures.
5. [network.hex](../../../../experiments/rolling_r02a_2_1/network.hex) is little-endian classic BPF decoded by xxd. It rejects other architectures and x32, returns EPERM for x86-64 syscall numbers 41–50, 53, 288, 299, 307 and 425–427, and allows the rest. This blocks socket creation, socket pairs, common connection and message operations and io_uring. Descendants inherit both restrictions. The original worker's additional filters still apply.
6. [sitecustomize.py](../../../../experiments/rolling_r02a_2_1/sitecustomize.py) checks isolation during startup and appends /deps without automatically running its .pth startup files. [probe.py](../../../../experiments/rolling_r02a_2_1/probe.py) requires the loaded sentinel before importing the supervisor. The sentinel observes OS enforcement. No Python path check creates the security boundary.

## Commands and test evidence

```powershell
$sha = '5b55c75171fae684778a5f6d754db9ad10c57ee836690d07ae059ce79a3bc965'
$entry = './experiments/rolling_r02a_2_1/isolated.ps1'
& $entry -Sha256 $sha -Mode check
& $entry -Sha256 $sha -Mode fault
& $entry -Sha256 $sha -Mode tamper
# Only after successful positive and negative controls
& $entry -Sha256 $sha -Mode suite
```

Run negative controls as separate invocations. Both deliberately throw. The initial Bubblewrap capability check needed an explicit user namespace flag. The corrected namespace check succeeded before the versioned tests.

| Mode | Observed result | Evidence |
|---|---|---|
| check | PASS, exit 0 | Five output groups. Startup canary listing and read failed with ENOENT, IPv4, IPv6 and Unix socket creation with EPERM. Public dependency read succeeded and writing was denied. Scratch read/write, dangling alias to the canary, fresh child startup, 86 pins, numerical imports, post-import denials, actual stress-worker cancellation, group reap and empty scratch passed. |
| fault | PASS, expected nonzero | A required missing bind caused Bubblewrap exit 1 before Python. No unconfined fallback. |
| tamper | PASS, expected nonzero | Modified staged filter copy rejected with configuration mismatch, Bash exit 65 and PowerShell failure. The pinned original stayed intact. |
| suite | PASS, exit 0 | All startup probes repeated before a fresh isolated supervisor. All 55 named synthetic checks passed, zero failed or skipped. Check names and entire deterministic object matched the original JSON exactly. Scratch empty on exit. |

[Captured suite output](suite_output.txt) includes the unmodified synthetic runner JSON and wrapper messages. The command took approximately 93.43 seconds of tool-reported execution time. The normal and injected sequences took 36.474 and 38.071 seconds. Maximum reported supervisor and worker RSS was 231,030,784 bytes, maximum sampling gap 44.063 ms rounded up, scratch 22,034 bytes and swap-out delta zero. These measurements exclude the outer wrapper from the runner's accounting. No real W1 processing occurred.

### Integrity recheck

The 86 original pins matched. Historical report and manifest digests recorded during the protected run matched after completion. The original lock and historical synthetic receipt also matched R02-A.1. No old file was edited.

```text
Pins matched 86
6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3 execution_manifest.json
7d61e9c7daf22d1ca4f17de4a2211bac5679803a6770b6bfb9db640270431340 decision_supplement.md
f39d41ce544974e169d74ad1792fb1e1d4b84e0b9f480b759c4ef9ebe029fbba execution_lock.md
189f735a23788f6b1a59dad5e9ab1b671af017ae52abe90854d46a3e8ae600c7 independent_review.md
c4a3eecc06cb6b1f636cf36c11a087dce3ca5aa61e87368d931d241de2087714 r02b_authorization_draft.md
05d2d43471bdf3c96f5b523bc7df7d09fd440c189b414e88949e7a671f48eb2d verification.md
2e453467b70a51734fe3aa90b558fff2118cc6404b274324ddecf218a0db2f70 synthetic_results.json
5b55c75171fae684778a5f6d754db9ad10c57ee836690d07ae059ce79a3bc965 remediation.sha256
```

## Remaining limits and independent review request

**P1-01 builder verification passed for the versioned entry only. Independent review pending.** A caller can still run the preserved old entry outside the isolation boundary. Do not use it for replay. The trusted host launcher, staging utilities, kernel and locally installed runtime trees remain trusted. Library trees are mounted read-only as dependency roots and are not individually hashed. This test does not certify hostile concurrent host changes, abrupt host loss or arbitrary inherited descriptors from a different launch environment. The original approval and replay limitations, full-scale serialization capacity, aggregate quotas and all P2 findings remain open. No live or R02-B authorization.

Please have an independent reviewer verify the eight manifest entries against the owner-held digest, compare public.sha256 with the historic lock, inspect namespace mounts, seccomp decoding, runtime trust and process inheritance, then repeat check, fault and tamper with artificial files only. Review the protected suite receipt against the original. Record any deviations and give a separate verdict. No external reviewer was invoked by this builder.
