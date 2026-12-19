# R02-A.2.3 | Synthetic isolation safeguards

19 December 2026 · Codex builder evidence · Review requested

**BLOCKED · R023-01.** The new safeguard harness passed 19 checks. The original monitor subsequently stopped the 55-case synthetic replay after 46 named completions. Do not accept the regression as complete. No retry was attempted.

[Individual results and timings](results.json) · [Safeguard output](safeguards.txt) · [Regression stop](regression_stop.txt) · [Integrity verification](integrity.txt)

The owner accepted the R02-A.2.2 PASS WITH WARNINGS decision and P1-01 for the versioned synthetic launcher under trusted-host assumptions only. This separate package addresses the four R02-A.2.2 P2 observations. It preserves the older R02-A.1 findings and historical evidence. No authority for a private or real W1 launch follows from these results.

## Bindings and operation

[Implementation](../../../../experiments/rolling_r02a_2_3/) · [18-entry SHA-256 manifest](../../../../experiments/rolling_r02a_2_3/remediation.sha256) · [Runtime inventory](../../../../experiments/rolling_r02a_2_3/runtime.tsv)

```powershell
# From the project root using PowerShell 7 and the registered WSL Ubuntu environment
$entry = './experiments/rolling_r02a_2_3/isolated.ps1'
$sha = '246635871ac82785f1408f4334eb6a5ebaf913347e11b32ac7916e5d99592e0a'
& $entry -Sha256 $sha -Mode verify
# Only after successful safeguard verification
& $entry -Sha256 $sha -Mode suite
```

The verify harness runs the same check, fault and tamper branches in separate sandbox invocations where applicable, sharing one verified staging tree. The fault branch requires a missing-mount error and exit 1. The tamper branch requires a checksum rejection and code 65 before sandbox startup. It corrupts a disposable filter copy last. The suite uses fresh staging and repeats the positive checks. No automatic reruns.

## Controls and evidence

- **P2-04.** safe.pl checks canonical path equality and directory type, rejects symbolic links, requires owner and mode 0700 for WSL run directories, verifies open, every read and close, then checks emptiness. Windows telemetry is an empty temporary directory on the verified host volume. Its permissions follow the Windows user temp ACL. Tests cover empty, nonempty, missing, mode 000, injected enumeration failure, final symlink and redirected parent. The launcher checks scratch before and after execution.
- **P2-02.** isolate.sh inventories the launcher from a separate process. It handles Bash's script descriptor and closes the recognized WSL terminal descriptor. FD 8 is for the lifetime lease and FD 9 supplies the filter to Bubblewrap. During Python startup sitecustomize.py enumerates /proc/self/fd using getdents64 on x86-64. Only standard pipes or /dev/null are accepted on 0–2. The inventory's own descriptor is explicitly accounted for and closed. A worker may also have the exact argument-designated synthetic memfd, checked for type, owner, zero links, 0600 mode, name, bounded length and all four seals. It becomes non-inheritable. The historic worker checks the payload digest under its additional restrictions. Unexpected descriptors are closed and startup aborts. Tests reject missing stdin, an extra artificial file and an unsealed memfd. A fresh child proved the standard-only set and an original routing worker consumed the sealed fixture successfully.
- **P2-01.** pack.ps1 builds a disposable archive of the existing installed packages, omitting tests directories, bytecode caches, .pyc and Parquet files. No package is installed or changed. runtime.pl scans the extracted dependency tree and the mounted interpreter, library and system roots before application startup. The TSV contains 21,953 file hashes, 334 link-target hashes and 129 versions (128 requirements.lock pins plus existing pip 26.3). Link hashes cover the literal target with a link and NUL prefix. The inventory includes CPU numerical libraries, Python 3.12.9, implicit 0.7.3, NumPy 2.5.5, SciPy 1.18.1, PyArrow 26.0.1, pandas 3.0.6, Bubblewrap 0.11.1 and network.hex. Exact byte comparison rejected an additional artificial package-tree file and passed again after its removal. SHA-256 of runtime.tsv is `48b7215834dfb68c7ee3a9335b557cbfc314fafbdd014804365115db684a2bf7`.
- **P2-03.** Each run has a fresh 128-bit identifier, dedicated owner-only WSL directory and an exclusive lease tied to the run ID, device and inode. Bubblewrap retains the lease via --sync-fd while the PID namespace lives. Parent-death handling and namespace teardown stop the workload. The test launched a separate artificial sleeper, waited for its ready marker, rejected recovery while locked, killed the disposable launcher, bounded the wait for lease release, checked the orphan marker, rejected a foreign top-level entry, then recovered only the identified run. The original guard also exercised worker cancellation and process-group reaping. No arbitrary PID signaling or recursive search for stale runs is used by recovery.

## Manual recovery

Use the exact 32-character lowercase ID from the RUN line of the interrupted synthetic launch. Inspect only the specific run under /var/tmp/r02a23-<numeric UID>. A surviving lease means the run is active. Never clear the lock or guess an ID. The explicit recovery command is `& $entry -Sha256 $sha -Mode recover -RunId $id`. It refuses active, malformed, redirected or unrecognized targets. Only a verified abandoned synthetic namespace is disposable, including everything within its dedicated scratch and dependency subdirectories. Never place unrelated files inside them. Success requires the run directory to disappear. Failure or recovery retains an owner-only sanitized receipt beside the run using its ID, status and timestamp. Keep the receipt for review. If identity, lease or cleanup cannot be verified, stop and preserve the remaining evidence. Recovery does not relaunch anything.

## Scope and limitations

The launcher trusts Windows, WSL, the kernel, host utilities, initial local software provenance, and the owner-supplied digest. Local fingerprints detect drift since registration. They do not authenticate upstream publishers or hostile simultaneous changes to host mounts. The versioned wrapper retains the prior namespace and network controls. No private dataset was used to challenge them. The synthetic guard's resource measurements exclude outer dependency staging. They cannot establish hard aggregate quotas.

Host power loss, forced Windows termination, VHD corruption and restart after host loss were not induced. Windows finally cleans the temporary transport archive and empty volume probe under normal handling. An abrupt Windows stop can leave those public temporary files behind. No automated Windows deletion is attempted during WSL orphan recovery. An interruption before a valid lease is recorded, incomplete receipt or damaged directory requires manual owner review. No claim of crash-proof persistence.

## Builder test history

The initial host descriptor check counted a transient directory enumeration FD and stopped. A separate inspector resolved that. A development sandbox stopped when the root was remounted read-only before scratch was mounted. The bind was moved earlier and the disposable orphan was recovered by ID. The first unsealed descriptor fixture used a missing Python os.memfd_create binding. It was replaced with the same native call the original worker uses. No historical regression suite ran during these failed safeguard attempts.

## Regression stop and verification

The final verify command exited 0 with 19 named outcomes including grouped modes and their nested checks. Durations overlap. The six descriptor and worker prechecks ran again before the original suite and do not add coverage. The suite command exited 1. At experiments/rolling_r02a/runner.py:188 the first artificial suffix worker was being monitored. At guard.py:184 and :97 the registered 100 ms interval check failed. The failing sample's exact elapsed time and cause are **UNVERIFIED**. The monitor did stop the run. There is no evidence here establishing a ranking failure.

The read-only case observer used Python monitoring on returns from ok and expect. The first 46 names matched the historical receipt in order. The other nine have no completion record. Timings measure elapsed intervals between completions including setup and worker waits. The output contains one execution failure and no completed full-suite receipt. The observer adds unquantified overhead. No model, selection, validation or artificial evaluation digest comparison is possible with this partial run. Historical expected values in results.json are clearly separated from absent new values. No inference about the missing results is warranted.

Both final WSL run directories were absent after exit and the sanitized failure receipt was present at mode 0600. Rechecking the 18 new entries, 8 accepted remediation entries and 87 historical public entries (original manifest and 86 pins) found zero mismatches. Original manifest SHA-256 `6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3`. Accepted R02-A.2.1 digest `5b55c75171fae684778a5f6d754db9ad10c57ee836690d07ae059ce79a3bc965`. The earlier saved suite output and the seven historical R02-A report/lock files listed alongside it in the prior verification evidence also matched their recorded hashes.

## Read-only review request

Review the launcher and evidence under the manifest above. Check directory enumeration and link rejection, descriptor identity and closure, lease lifetime, refusal of unrelated targets, runtime inventory coverage and provenance, and the monitor stop. Examine whether the interrupted run provides enough timing evidence to diagnose R023-01. Do not rerun or loosen the limit. Independent review is pending. No P1-02, P1-03, P1-04, live launch, private input or deployment work is authorized here. Owner decision is required before another attempt.
