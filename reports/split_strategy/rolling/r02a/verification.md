# W1 · R02-A Codex verification

**Synthetic integration passed. No private launch authority.** On 19 December 2026 the [synthetic launcher](execution_lock.md) exited 0 with **55 named checks passed**, no failures or skips. The [saved worker evidence](synthetic_results.json) lists every check. A trailing True or False in a case name identifies the injection flag. It is not a pass/fail value.

## 1. Evidence classes

- R01's 27 historical toy tests remain separate and were not counted here. Current scalar and contract checks exercise the NI boundary, arrival rules, time groups, grant rejection, support floors and pairing. No actual statistical inference ran.
- The [synthetic adapter](../../../../experiments/rolling_r02a/a2.py) ran the actual cleaner, direct keys, alias fitting and resolution, sorted mapping lookups, LatestColumn field selection, sparse play counts, content hashing, DF/IDF and profiles, confidence conversion, popularity, Item-KNN graph and truncation, actual implicit CPU ALS on artificial data, Hybrid head retrieval and fusion, shared ranker and benchmark metrics at 5/10/20. It uses a synthetic in-memory orchestrator and JSON sparse payloads rather than the private bundle readers. This cannot certify production adapters.
- Per sequence, the fixture routed 843 synthetic prefix events, 365 validation, 365 development evaluation and one outside. The training array was 120 × 39 with 723 observed pairs. One eligible alias and one conflict were retained. All five arms used the same warm support per segment, 120 listeners / 241 positive pairs repeat-allowed and 120 / 120 novel. Two unsupported queries remained visible. Three cold synthetic listeners received full fallback from each personalized policy. Unknown −1 indices were masked. No recommendation accuracy estimate is reported.
- A second fresh sequence changed holdout metadata and checked the effect of adding an outside event on prefix membership. The prefix data, metadata, IDF, fitted state, ranking metrics, decision and both phase digests matched. The check covers these artificial mutations. It cannot establish historical availability. The second sequence was a deliberate synthetic repeat, not an independent review.
- Negative checks covered aliases, foreign origin, missing support, changed paired denominators, unauthorized stage input, evaluation-based selection, descriptor digest mismatch, forged or reused grants, receipt tampering, wrong modes, failure before atomic publication, overwrite denial and cleanup. The kernel seal mask was checked on both sides and a wrong descriptor digest was actively challenged. Each normal worker denied an open, socket and fork after bootstrap.

## 2. Measured resource evidence

WSL Ubuntu CPython 3.12.9, host drive C, single CPU affinity. RSS is monitored supervisor plus the one stage worker with worker exit high-water checks. Private storage here measures regular file payloads in synthetic scratch. IPC buffers are memory. Timer starts per protected sequence and excludes suite setup, other negative cases and PowerShell launch.

| Sequence | Wall s | CPU s | Peak RSS MiB | Scratch bytes | Samples | Largest gap ms | Minimum free GiB across volumes | Swap-out delta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Normal | 45.218 | 15.583 | 214.79 | 22034 | 4819 | 41.149 | 12.97 | 0 |
| Injected replay | 45.949 | 16.162 | 215.58 | 22034 | 4870 | 35.579 | 12.98 | 0 |

**Real reduced-limit trials** used the same supervisor with tighter gates. Limits are sampled, so detection can exceed the trip point before termination. No deliberate host exhaustion.

| Trial | Reduced gate | Observation | Result |
|---|---:|---:|---|
| Sleeping worker | 0.35 s wall | 0.3527 s | Process group killed and reaped |
| Busy loop | 0.25 s CPU | 0.250129 s | Killed and reaped |
| Memory allocation | 56 MiB RSS | 61.82 MiB | Killed and reaped |
| Cancellation | 0.18 s | 0.183 s | Killed and reaped |
| Real receipt writes | 4,096 bytes | 3,513 bytes stored | Next oversized publication blocked |

Free space, swap-out and monitoring gaps were measured during successful runs. A low-free-space reading, swap increment, missing fields and a stale sample were **injected** to exercise fail-closed branches. Those challenges did not fill a disk or force OS swap. Active process checks enforce a one-worker topology. Scratch writes are supervisor-mediated. An OS-enforced aggregate filesystem quota and a hard cgroup-wide RSS ceiling are not verified. No claim of full-scale readiness.

## 3. Reproduction and limitations

All 86 [manifest references](../../../../experiments/rolling_r02a/execution_manifest.json) matched. Reconciled the original R01 manifest, all 14 registry pins, S01 counts and the original 227-file public inventory, excluding the new packages. The Phase 06 evaluation lock and W3 supplement remained unchanged. No private dataset or model was inspected or rehashed.

The first integration smoke test stopped at implicit's lazy BLAS configuration read after sandbox closure. The check now runs before input decoding. Two descriptor smoke attempts stopped because the WSL Python build lacked named seal constants and os.memfd_create. The worker now uses Linux x86-64 seal constants and libc memfd_create. The protected smoke check passed. A preliminary 46-check run passed before the final fixture pins and additional release checks. Only the final 55 checks count.

**Synthetic digests**

- Model `a7fc77b797402060113cb8f5566becd6b62b709c177437158e1a519eb2277133`
- Selection `737e98f585a06e47f4cf9571831479fd497f4c2d26f4b962682b05d1c5028a3f`
- Validation `0f7e1d6c9798b7f015ce58bf6a7b4107e9d68e8cd0b0537c3397996bfd0ffdca`
- Artificial evaluation `71408f05ab9832c7c2583ae34ab62a418b2bd9861a55e28e46e27b7f8ccaf11e`

**Review disposition.** No unresolved leakage was observed in the tested synthetic cases. Synthetic-only capabilities, local HMAC issuance, execution under trusted bootstrap code and temporary receipts are not external authorization. A live router, production serialization, durable anti-replay authority, enforceable aggregate limits and independent review remain outstanding. See the [withheld R02-B draft](r02b_authorization_draft.md). No provider was invoked for independent verification. Stop for owner review.
