# P06A.6 Stages 1–2 · Independent static review

16 December 2026 · **PASS WITH WARNINGS** · OpenCode read-only reviewer opencode/hy4-flash-free · Session `ses_d828ebb42ffer4JfbTa0i5cLkE` · Exit 0

OpenCode reviewed the [registration](diversity_experiment_registry.md), [manifest](../../configs/diversity_v1.json), [synthetic rule](../../experiments/diversity_v1/rule.py), [tests](../../experiments/diversity_v1/test_rule.py), [builder evidence](diversity_stage12_verification.md), [proposal](diversity_improvement_plan.md), [D03 findings](novel_discovery_closure_review.md) and [evaluation plan](evaluation_plan.md). It executed no commands, tests or scoring and accessed no datasets. There were no confirmed P0 or P1 findings.

| Review item | Independent conclusion |
|---|---|
| Registration | V-R and V-N agree across the registry and manifest. Live execution is disabled. |
| W1 | Resolved in the immutable registration and implementation. The first nine positions remain fixed. |
| W2 | Resolved. The minimum is ceil(N/5) independently per protocol. At 138 lists, 27 swaps yield 1.9565 percentage points and 28 yield 2.0290. |
| Determinism and eligibility | Ordered native scan at 11 then 12 is idempotent and preserves fallback. Test logic covers boundaries, ties, credits, invalid inputs, separate counts and N=1–500. |
| W3 | Open by design. The registry specifies three relevance contrasts and paired lower bounds per protocol. Advancement requires separate authorization, a new execution lock and actual verification. |

**P3 W1-doc.** The reviewer flagged the older proposal’s “ranks 1–8” wording and suggested a supersession note. The builder preserved the fingerprinted source and placed the clarification here and in README and Tracking. The immutable v1 registration supersedes that wording. **Ranks 1–9 inclusive stay fixed.** This documentation note follows review. No source or registration changed.

The static review supports Stage 1–2 acceptance only. Codex ran the synthetic tests and fingerprint checks. OpenCode did not independently attest file hashes, environment, measured time or memory. The prior builder run used the reviewer’s recommended test command. The owner retains the next decision.
