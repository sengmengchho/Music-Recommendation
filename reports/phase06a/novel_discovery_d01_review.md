# Independent D01 and REV-02 review

15 December 2026 · OpenCode read-only reviewer, hy4-flash-free, “P06A.5 D01 independent safeguards review” · **PASS WITH WARNINGS** for D01. No confirmed P0/P1.

The reviewer inspected the preflight, experimental module and synthetic test source supplied as text. It verified the exact-set manifest and mutation checks, synthetic 512/RRF60 implementation, original weights, history threshold, stable pairing logic, protocol-separated digests, exclusive owner-only writes and budget checks by inspection. The reviewer ran no commands and had no private data. It received selected helper names and the builder's counts. It did not independently recompute file hashes, inspect all imported helpers or reproduce test results. [Builder checks](novel_discovery_d01_preflight.md) · [Execution manifest](../../configs/novel_discovery_d01_execution.json)

**REV-02 — Historical limitation accepted; prospective mitigation pending verification.** The owner accepted H04's missing independent trace without replay. D01 verifies the proposed mechanism synthetically. Verification of the live integration remains outstanding.

| Finding | Disposition |
|---|---|
| D01-R1 · P2 | Exact cross-arm identities and private ranking parity are unverified. The digest writer checks its own key list for validity. A future coordinator must explicitly compare reference and candidate keys before inference. Require all four legacy combined hashes and retained 256 anchors. Historical H02 512 hashes are missing. Decide whether to accept fresh within-run 512 parity as prospective evidence only. |
| D01-R2 · P2 | The Python open hook blocks known historical filenames. It cannot guarantee isolation for renamed inputs or native Arrow paths. D01 uses streamed SHA-256 and has no validation reader. Before live D02 require a strict resolved-path and fingerprint allowlist, deny redirects and unauthorized opens, pass only verified handles to the reader and test bypass attempts with synthetic Parquet fixtures under independent review. |
| D01-R3 · P3 | Independently check the extended manifest, helpers, pinned config and test output before D02. The current builder checks include all three previously omitted helpers. |
| Resource observation · P3 | The hash-only runner writes zero scratch and passes zero to its guard. For D02 measure run-directory usage and enforce scratch, swap, launch memory and runtime bounds through execution. |

The [pairing audit](novel_discovery_reference_pairing_audit.md) documents what can be verified without new scoring. The [D02 request](novel_discovery_d02_authorization_request.md) carries forward the open findings. No authorization follows from this review.
