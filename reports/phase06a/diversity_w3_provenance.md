# W3 · Input provenance and fingerprint reconciliation

16 December 2026 · Public-only builder inspection. No private path was probed. The [manifest](../../configs/diversity_w3_execution.json) lists exact project-relative paths, SHA-256 values and runtime pins. Its 198 distinct entries include overlapping v1 (16) and E01 (176) sets, registration, source, tests, templates, prior receipt and run record. Historical scripts are pinned as files only. No historical scoring, test data or outcome artifact is an input.

| Public anchor | Reconciled SHA-256 |
|---|---|
| [Diversity v1](../../configs/diversity_v1.json) | `8201d87c1bc17ce66da99960c280cf2e6ce88c209a1f464e4ca385505b4f5538` |
| [D02 E01](../../configs/novel_discovery_d02_e01_execution.json) | `e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09` |
| [Run record](novel_discovery_d02_run_record.json) | `e912582b6510d178eef34fd010c9250d16c275c83b87b3692aa2c527a2ef53c6` |
| [Receipt](novel_discovery_d02_verification_receipt.json) | `734e4a9e7dfd4fa8525ed83291946739b23bfe6f885dc747d878e2bb600c7dfa` |
| [Public projection](novel_discovery_d02_results.json) | `ae2c85add05d05b5e1c782853d68eb0e8da51aa7705ec92c9002fc1383757d8d` |

Expected private E01 SHA-256 `f0c0bbace68c6c04e1648bf0ef4e5ca2f82b19e95c2adb40833eb1f7a7ae1c26` agrees in the public run and receipt. **No current private hash, existence, permission or content check** was performed. The prior 27 private declarations match D01. They are excluded from current access. Historical grant, run and receipt agree on E01, prior verification flags and rejection. The receipt is the prior builder’s attestation. A matching hash chain cannot independently attest runtime behavior.

The [E01 writer](../../experiments/discovery_e01/evidence.py) retains per-protocol opaque tokens, position, stratum, eligibility, denominators, arm metrics and row bindings. The [verifier](../../experiments/discovery_e01/verify.py) checks structure and support. Its check_records and check_archive functions are reused on fictional data only. W3 does not call the D02 recomputation procedure. The v1 original arm hashes agree with E01’s cross-protocol anchors. Per-protocol order, pairing and native-boundary digests remain inside the private proof. Prior support anchors, copied without row access, specify 170 total queries, 138 warm, 32 cold, 134 repeat and 109 novel eligible warm queries with 24,595 and 3,561 positives respectively. These are historical expectations only.

The [retention contract](novel_discovery_d02_e01_remediation.md) omits actual ranked items, histories and identity mappings. Neither the projection nor order hashes supply item credits or play counts at 10–12. Any separately approved opportunity source must bind original per-protocol digests, training catalog artist credits and raw training counts, source order, timestamp, masks and fallback lineage. No positional archive was searched for or presumed available.

WSL matched the Python binary, libseccomp, dependency lock and all 128 package versions. The W3 primitives import NumPy and pinned E01 validation and v1 slot helpers. Filter testing uses the pinned [Linux isolation helper](../../experiments/discovery_d02/isolation.py). No model loader is needed. Package versions do not attest every installed binary.
