# R02-B · W1 pilot authorization draft — withheld

**No live approval is being requested.** R02-A is a synthetic-only builder package. Its digest cannot authorize a live launch. Owner review and an independent read-only review of the W1 protections remain outstanding. No external reviewer was invoked.

## Preconditions for a separate decision

1. Preserve the R01 and R02-A manifests. Review NI strictness, historical contamination, the event-time-only limitation and full five-arm recipe parity. Document independent findings and owner disposition.
2. Separately authorize preparation and review of a live adapter and a new manifest without private access. Replace the artificial-only descriptor source with an isolated, bounded training-file router. Require an external owner-issued, single-use signed B release bound to that new digest and a durable spent-grant ledger across restarts. A local synthetic nonce is insufficient. Require fresh integrity verification and approval before any private read.
3. Prove OS-enforced process-tree memory, CPU and aggregate scratch limits, real volume and swap telemetry, denial of nonallowlisted files even during bootstrap, secure cancellation and fail-closed cleanup in the target environment. R02-A tests shared limit logic and native denials, not a production quota or real-data launch. Require private-output permissions and immutable receipts. No manual override on missing control.
4. If separately approved for B after these gates, admit only the original train.parquet on one authenticated read-only descriptor. Expected SHA-256 `a0bf9f8f9524e94eb8cb0edd80d781d1f842b6a4d29cc3e5882855ddca121058`, 6,549,970 rows. No original validation or historical test access. Use the [W1 boundaries](decision_supplement.md). The routing worker may verify the entire source hash and classify times. Never release evaluation fields to training, validation or selection. No persisted experimental raw copy. Enforce R01 numerical limits and stop on count, integrity, support, resource, access or chronology failures.
5. Verify W1 prefix and local catalog. Validation expectation is 123 warm and 5 cold listeners, 122 / 24,345 warm repeat-allowed listeners / positive pairs and 110 / 3,238 warm novel. Require identical queries, catalog, binary positives, tie and fallback policy, no tuning, and warm validation selection only. Seal the decision and stop. B can never authorize development evaluation. Separate C authorization, selection receipt verification, frozen artifacts and a C-specific capability would be required. No evaluation release, further origin, deployment, W3, P06A.7 or Phase 07 work.

## Proposed private structure

All paths below are symbolic, never opened during R02-A. Use a new isolated WSL location, owned by the operator, directories 0700, files 0600, umask 077. No cross-run links. Stage access by isolated descriptors, since equal Unix ownership alone does not separate stages.

```text
<private-root>/rolling/W1/<approved-run-id>/
  authority/     signed release, durable spent marker and manifest
  router/        signed counts and lineage digests, no raw replicas
  prefix/        aliases, mappings, sparse counts, catalog, IDF and provenance
  fits/          per-arm fitted artifacts and parent hashes
  validation/    query masks, relevance, native and fallback evidence
  decision/      frozen validation selection and artifact receipts
  telemetry/     high-water marks, stop records and cleanup receipts
```

No evaluation directory in B. C would be a separate run namespace with narrowly granted read access to frozen state. Keep failed releases spent. Retain private evidence through owner review, then delete only approved new scratch under a verified target. Publish suppressed aggregate summaries only.
