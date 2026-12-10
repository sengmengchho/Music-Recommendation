# Phase 02 completion report

**Status** — In review. Phase 02 implementation and verification are complete. Owner approval of the audit and proposed preprocessing policy is pending. Phase 03 remains locked.

## Deliverables and evidence

| Task | Deliverable | Result |
|---|---|---|
| P02.1 | [Audit design](../docs/phase02_audit_design.md), `src/data/load.py`, `configs/data.yaml`, reader fixtures | Projected, bounded batches and documented exact versus estimated distinct counts. |
| P02.2 | [File profile](phase02_file_profile.md), `src/data/audit.py`, `scripts/audit_dataset.py` | Five files, 30 fields per file and 8,095,075 scanned rows. Tags are null-only in 2022–2025 and non-empty on 4,670 rows in 2026. |
| P02.3 | [Temporal profile](phase02_temporal_profile.md), `src/data/temporal.py`, `scripts/audit_temporal.py` | UTC timestamps agree across representations. The November 29 burst accounts for 1,377,522 rows. |
| P02.4 | [Identity profile](phase02_identity_profile.md), `src/data/identity.py`, `scripts/audit_identity.py` | 28,459 users. MBID coverage is 2.93% and MSID coverage is 100%. Ambiguous identifier mappings are documented. |
| P02.5 | [Quality profile](phase02_quality_profile.md), `src/data/quality.py`, `scripts/audit_quality.py` | Zero exact user/MSID/timestamp duplicate groups and 82,148 metadata-only candidate groups. Duration is missing on 63.69% of rows and genre is present on 623 rows. |
| P02.6 | [Activity profile](phase02_activity_profile.md), `src/data/activity.py`, `scripts/audit_activity.py` | 2,130,618 provisional items, 2,704,231 distinct pairs and 99.9955% sparsity. The top 1% of listeners account for 84.04% of rows. |
| P02.7 | [Provenance and privacy review](phase02_provenance.md), `src/data/privacy.py`, `scripts/check_report_privacy.py` | Extract provenance, consent and redistribution terms remain unresolved. Local deliverables contain aggregate evidence. |
| P02.8 | [Dataset audit](dataset_audit.md), [EDA notebook](../notebooks/01_dataset_exploration.ipynb), four figures, `src/data/consolidation.py`, `scripts/audit_data.py`, consolidation fixtures | Five complete cross-report file lists match the configured baseline. The 42 published checks passed. The executed notebook compared two candidate windows and reconciled every raw row for each. |
| P02.9 | This report, [tracker](../Tracking.md) and [update log](../UPDATE.md) | The audit evidence and proposed policy are ready for the owner's decision. |

## Split evidence

| Candidate | Train rows | Validation rows | Test rows | Test rows outside Nov 29 | Validation listeners (cold) | Test listeners (cold) |
|---|---:|---:|---:|---:|---:|---:|
| Row-based 80/10/10 | 6,476,059 | 809,495 | 809,521 | 6 | 19,941 (19,781) | 23,467 (23,340) |
| Two 14-calendar-day holdouts | 6,549,970 | 60,025 | 1,485,080 | 107,558 | 170 (32) | 28,444 (28,268) |

The second candidate starts validation on November 3 and test on November 17 at 00:00 UTC. November 30 is partial. It provides more test data outside the burst and gives validation only 0.74% of raw rows. The two holdouts have sharply different listener populations, and approximately 99.4% of its test listeners are absent from its training window. Cold item counts and provisional MSID coverage are in the notebook.

## Proposed preprocessing policy

- Preserve source lineage, genuine repeat listens and the difference between missing and empty tags. Assign one primary reason to each exclusion and enforce input = retained + excluded.
- Keep sparse metadata nullable. Treat the 82,148 groups as duplicate candidates. Use stable identity evidence before excluding any event from a candidate group and record the reason for each confirmed exclusion.
- Use validated user IDs. Prefer valid recording MBIDs and use namespaced MSIDs for fallback. Record ambiguity and apply learned mappings using training or as-of-time evidence.
- Compare the two chronological windows on cleaned data. Keep equal timestamps together and retain cold users and items for reporting. Set final cutoffs before training using temporal support, row volume and warm/cold coverage. Report evaluation denominators for November 29 and the rest of the holdout.

## Verification

- `.venv/bin/python -B scripts/audit_data.py` exited 0 and rebuilt the report and four figures. All 42 published checks passed, with zero discrepancies across 8,095,075 rows.
- All notebook cells executed in 26.8 seconds in the repository's WSL environment. Both candidate partitions reconciled to the input row count.
- `.venv/bin/python -B -m pip check` exited 0 and reported no broken requirements.
- The WSL test suite passed 104 tests in 37.74 seconds with zero failures or skips, including source SHA-256 checks.
- A temporary report with its entire temporal file list removed exited 1. The previous Markdown remained intact and no replacement figures were written.
- The [privacy scan](phase02_privacy_check.json) covered 26 text files, including decoded notebook text. It found zero matches for usernames of at least 12 characters and zero host-path matches.

## Risks and owner decision

R-002 carries into schema harmonization. R-005 and R-006 carry into split and coverage verification before training. R-003 and R-007 cover unresolved source terms and disclosure risk, including small cohorts. Keep the dataset and evidence private pending the governance decision. Deferred Phase 01 review items REV3-01 and REV3-02 remain tracked for release.

Please approve the audit and proposed preprocessing policy, or record the changes you want. Record Phase 03 authorization separately if you want implementation to begin.
