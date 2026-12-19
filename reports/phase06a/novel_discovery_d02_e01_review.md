# D02-E01 independent review

15 December 2026 · OpenCode · **PASS WITH WARNINGS** · Read-only static review

The reviewer examined all seven files in [discovery_e01](../../experiments/discovery_e01/), both D02 execution manifests, the [registry](novel_discovery_experiment_registry.md) and [aggregate verification report](novel_discovery_d02_e01_verification.md). No commands, edits, private records or live data were involved in the independent review. No blocking defect was identified. OpenCode confirmed the additive pin set, retained statistical inputs, independent calculation logic, attribution before head release, rank movements, public allowlist and separate authorization gate. The reviewer did not rerun tests or rehash files.

| Finding | Evidence and disposition |
|---|---|
| L1 · P2 · Hash assurance | Static inspection confirmed that the original pins agree across manifests. Builder verification matched all 176 public paths on Windows and WSL. The 27 private hash strings are unchanged. Recheck actual inputs and execution pins at any authorized launch. |
| L2 · P2 · Scope of statistical verification | The verifier can reproduce inference from saved scores. It checks four archived reference rankings. The combined ranking has no external historical anchor. Reproducing decisions cannot independently establish that scoring was correct. Preserve the fresh within-run checks and report this limitation. |
| L3 · P3 · Fourth support field | [Denominator construction](../../experiments/discovery_d02/comparison.py#L21) identifies the fourth count as excluded cold-item positives. [The coordinator](../../experiments/discovery_e01/comparison.py) checks the entire vector before candidate scoring. [Offline verification](../../experiments/discovery_e01/verify.py#L172) reconstructs total listeners, supported listeners and eligible positives. Excluded cold items do not enter any paired statistic. Their count cannot be independently reconstructed from the minimal retained rows. No additional listener data collected. |
| L4 · P3 · Authorization linkage | The verification report is outside the executable pins. No live gate is present. A fresh owner decision must explicitly bind the [corrected manifest](../../configs/novel_discovery_d02_e01_execution.json) to SHA-256 `e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09` before any live action. |

The original D02-PRE-03 and D02-PRE-04 observations remain recorded in the [original review](novel_discovery_d02_preflight_review.md). No live inference, launch clearance or owner acceptance follows from this review.
