# R01 · Temporal leakage safeguards

The control unit is an origin with immutable cutoffs A, B, C. A is the last permissible information boundary for all learned state and histories. B starts the suffix. No prefix observation may equal A. See the [calendar](rolling_protocol.md).

| Failure | Required prevention | Evidence required for a future run |
|---|---|---|
| Future donor raises popularity or item similarity | Strict t < A across all listeners for counts, edges and factors. No later history threshold. | Maximum timestamps, event totals, stage fingerprints and future-injection parity. |
| Imported listens become visible too early | Preserve event-time limitation. When reliable arrival fields exist, require both event and arrival before A. | Observed-time coverage, exclusions and support under any stricter policy. |
| Alias mapping or metadata comes from the future | Direct prefix keys only. Freeze alias table, field provenance, dictionary and IDF before validation. | Known-conflict counts, metadata times, prefix-only document counts, ID-order hash. |
| Leaked validation profile or changed novelty | Build one prefix history per listener. Never append validation. Identical history across both protocols and phases. | Per-origin masked set equality and repeat/novel reconciliation. |
| Cross-window cache or factor reuse | Artifact identity includes input, code, recipe, dates, seed, stage and parent hashes. Clear all caches and processes at origin change. | Reject stale artifacts even when dimensions match. |
| Cold-start accident | Mask index −1 before indexing. Keep cold item and unsupported burden. No fabricated seed tracks. | Four-way cohorts, empty histories, eligible denominators, fallback ledger. |
| Tuning with a suffix or later origin | Use only current validation to record the shadow leader. Freeze all recipes beforehand, lock selection before suffix. | Read capabilities, validation digest and timestamped decision receipt. |
| Reusing dependent data | Keep overlapping roles visible and cluster observations by listener. No suffix pooling with validation. | Origin membership, cohort sizes and unique listener support privately reconciled. |
| Historical knowledge influences policy | Explicit disclosure of past choices. Never characterize the exercise as prospective production simulation. | Separate owner-approved future source, availability checks, independent holdout and scoring lock. |

### Required isolation for any real pilot

Use an owner-only launcher, private 0700 directories, 0600 files, umask 077 and no symlinks. Open only allowlisted, hash-pinned, single-link, owner-controlled regular inputs on verified descriptors. No directories of private historical records scanned. Use separate capability-limited processes for partition routing, prefix work, validation and suffix access. The trusted router may read the approved file for hashing and time filtering. Decode only projected fields in bounded batches. Use timestamps first and do not forward excluded rows. Source file hashing covers outside rows too. The training process must never receive the full source descriptor.

Native restrictions must deny new file opens outside the exact allowlist, process escape and network access. Kill the full process tree on failure. Keep full receipts and identifiers private. Publish only approved aggregates. Suppress cells involving 1–4 listeners and complements or differences that reveal them. Never emit errors containing rows, usernames or absolute private paths. Roll back by isolating failed output and preserving a sanitized failure receipt. No automatic rerun.

**Evidence boundary.** The R01 suite exercises synthetic examples, including a denied file open. It does not implement or certify the real routing sandbox, process monitor, transaction receipts, actual cohort pairing or availability dates. Those require a separate reviewed execution lock.
