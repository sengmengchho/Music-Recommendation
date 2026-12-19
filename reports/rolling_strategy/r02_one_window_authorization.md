# R02 · One-window pilot authorization request

**Pending owner decision. No execution authority.** The proposed pilot uses **W1 only**, the earliest registered S01 origin. It comes first by time, without choosing a window based on score or favorable support. W1 fits entirely in the previously approved training partition. It needs no access to the original validation file or historical test file.

## Decision A · Prepare and review a W1 lock

Authorize an isolated runner, synthetic verification and a public lock proposal only. Pin source paths and native isolation, dependencies, environment, hashes, calendar, all five recipes, eligibility, metrics, output contracts, cap enforcement and cleanup. Demonstrate synthetic late-data poisoning, stage isolation, deterministic replay, cancellation and denial of unapproved reads. Preserve all frozen artifacts. Do not open private data under Decision A. Return an exact execution digest and any unresolved findings before Decision B. Codex builder verification does not replace independent review.

## Decision B · Separate future approval of a locked W1 pilot

This decision would require explicit owner approval of the reviewed lock digest. It is **not requested for immediate execution**. The proposed scope is one run with no automatic retry.

| Stage | Scope |
|---|---|
| Protected input | Only the original train.parquet descriptor, SHA-256 `a0bf9f8f9524e94eb8cb0edd80d781d1f842b6a4d29cc3e5882855ddca121058`, 6,549,970 rows. Match the [approved receipt](../phase03_validation.json). |
| Prefix | Before 2026-09-22 00:00 UTC. 6,378,617 events, 168 listeners, 1,341,551 keys, 1,595,351 pairs. New private W1-only features and five fixed research policies under [contract](feature_engineering_contract.md). |
| Validation | Sep 22 inclusive to Oct 6 exclusive. 56,596 events. Verify 122 / 24,345 allowed and 110 / 3,238 novel warm listener / pair counts. Record the shadow decision on validation only. |
| Outside | Exclude 58,791 original training rows at or after Oct 20. The 60,025 original validation rows complete S01's outside total of 118,816 by public arithmetic only. Never open that second file. |
| Release gate | Require prefix verification, validation decision and policy-specific output digests before unlocking any suffix outcomes. Stop and return for a separate owner scoring decision. |

## Decision C · Optional separate W1 suffix release

After review of the B receipts, authorize one frozen development suffix evaluation from Oct 6 inclusive to Oct 20 exclusive, 55,966 events. Check allowed 122 / 24,932 and novel 102 / 3,332 before scoring. No refit, updates, threshold changes, substitutions or selection from suffix results. The five-arm comparison is descriptive only. The suffix is already inside historical training and cannot provide independent confirmation.

### Outputs and stops

Return an aggregate report, resource and integrity receipts, support by protocol and cohort, masked catalog checks, unsupported and fallback burden, adverse findings and a traceable private lineage record. Follow the [resource gates](resource_estimates.md), [temporal controls](temporal_leakage_safeguards.md) and [analysis rules](evaluation_plan.md). Stop immediately on any failure or mismatch, including support below either minimum. Protect all row-level evidence in isolated owner-only WSL storage. Propose retention through owner review and verified deletion of new scratch only after the owner approves disposition.

No W2, W3-roll, S02, P06A.6 W3, P06A.7, Notebook 03, historical test, data acquisition, serving benchmark, deployment changes, Phase 07 or Git actions. Each later step requires a separate decision.

**Suggested owner response if ready:** “Accept R01 and authorize R02 Decision A only, W1 lock preparation and synthetic verification. No private access or live execution.”
