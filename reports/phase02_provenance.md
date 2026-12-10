# Phase 02 provenance, sampling and governance notes (P02.7)

**Status:** Completed 2026-12-09. Read-only governance review; no raw data was modified, copied or published.  
**Scope:** P02.7 — investigate dataset provenance, sampling/completeness and license/redistribution rights; protect raw usernames.

## 1. What is actually present

| Item | Evidence |
|---|---|
| Authorized source | Five Parquet files in `data/raw/`: `listenbrainz_2022_prepared.parquet` … `listenbrainz_2026_prepared.parquet` |
| Size / rows / fields | 276,198,349 bytes; 8,095,075 rows; 30 top-level fields per file |
| Checksums | SHA-256 recorded in `reports/dataset_manifest.json`; all five match the manifest |
| Parquet writer | `parquet-cpp-arrow version 26.0.1`, format version 2.6, 2–3 row groups per file |
| Footer key-value metadata | Only `ARROW:schema` and `pandas`; no `source`, `provenance`, `license`, `creator`, `collection`, or `consent` metadata |
| Archive | No `data.zip`, license, notice or provenance file exists in the repository working tree or Git history (max-depth search and `git log --all --name-only`) |
| Manifest statement | The five extracted files are the owner-authorized baseline; `data.zip` is not required, was not recreated/downloaded and was not hashed |
| README statement | The files are described as prepared ListenBrainz data “extracted from the supplied `data.zip`”; the archive itself is not present |

**Conclusion:** the local files prove what the prepared data *is*, but they do not prove where it came from, how it was selected, who consented, or what redistribution rights apply. Those remain owner-attested facts, not facts recoverable from the files.

## 2. Source lineage and collection signals

The prepared files are not a single uniform ListenBrainz API export:

| Signal | Evidence (P02.3–P02.6) |
|---|---|
| Time coverage | 2022–2025 cover full calendar years; 2026 runs from 2026-01-01 to 2026-11-30, so it is a partial year/snapshot |
| Nominal-year user counts | 107 / 117 / 125 / 135 / 28,458 for 2022–2026 |
| Rows per user | 9,915 / 10,773 / 11,695 / 11,118 / 99 for 2022–2026 |
| Median distinct items per user | 2,515 / 2,579 / 2,299 / 2,608 / 20 |
| Earlier-user overlap with 2026 | 106/107, 116/117, 124/125, 134/135 |
| Submission clients | 2022–2025 have 15–23 distinct clients each; 2026 has 534 |
| Top submission clients | `ListenBrainz lastfm importer v2` (4,229,158 rows); `Spotify Extended Streaming History Importer` (1,818,838 rows) |
| Music services | 109 distinct labels; `spotify` is the largest (2,206,471 rows) |
| Spotify reference | Non-null on 381,001 rows (4.71%) |
| Genre / tags | Genre non-empty on 623 rows; tags non-empty on 4,670 rows, all in 2026 |

**Assessment:** the annual files are almost certainly *not* an unfiltered, random ListenBrainz sample. The 2022–2025 files look like a small cohort of very heavy listeners (mostly Last.fm-style imports) whose users nearly all reappear in the much broader 2026 file, which also contains many Spotify Extended Streaming History imports. The exact selection rule, source query, extraction date and whether the earlier files were curated deliberately are **unknown**. P02.8/P03.5 must therefore report per-split user coverage and avoid claiming representativeness.

## 3. Privacy

- The raw files contain `user_name` in addition to `user_id`. Names are present on all 28,459 distinct identities; the shortest name is 2 characters and the longest is 41.
- No username, raw listener history, host path or account URL was written to the Phase 02 reports. The `reports/` and `docs/` outputs use aggregate counts and public recording metadata only.
- `scripts/check_report_privacy.py` builds the exact name set, tests names of at least 12 characters by exact substring against 21 project text files, and scans for host-path patterns. Actual result: **28,459 names, 5,834 long names checked, 21 text files, 0 name matches, 0 host-path matches** (`reports/phase02_privacy_check.json`). Names are never printed by the check.
- The 2–3-character names (254 of 28,459) cannot be tested reliably by substring matching without false positives; the check excludes them and records that limitation. The stronger control is architectural: only the P02.4 identity audit projects `user_name`, and it aggregates counts rather than emitting values.
- The 2022–2025 cohorts are small (107–135 users). Even aggregate cohort statistics can be sensitive when a cohort is this narrow. Do **not** publish per-user activity, per-user top items, raw histories, or any table that could isolate an individual. Public demo content must be synthetic or thresholded aggregate output.

## 4. License and redistribution

**No license, terms, consent record or source URL for the prepared extract is present locally.** The README’s ListenBrainz background links are general references, not a verification of this dataset’s provenance or terms. The presence of Spotify-derived metadata (`spotify_reference`, Spotify importer clients) means that at least some rows may carry third-party terms beyond any ListenBrainz data license.

Until the owner provides written provenance and terms:

- Treat the five files and any row-level or user-level derived data as **private/local-only**.
- Do not publish the raw files, per-user histories, username mappings, or unthresholded cohort tables.
- Aggregate reports already produced may be shared only after owner review; they are evidence for this project, not a public dataset release.
- Do not claim that the data is CC0, public domain, or freely redistributable based on the ListenBrainz name alone.
- Do not upload the data to external services, hosted notebooks or model providers.

## 5. Unknowns that require owner input

| ID | Unknown | Why it matters |
|---|---|---|
| PV-01 | Original source URL/query, extraction date and preparation script | Reproducibility and lineage |
| PV-02 | Whether 2022–2025 were deliberately filtered to a heavy-listener cohort | Representativeness, split validity, claims about cold users |
| PV-03 | User consent/notice and permitted research use | Privacy and ethics |
| PV-04 | License/terms for the prepared extract and for Spotify-derived fields | Redistribution and public demo |
| PV-05 | Whether `user_id` is stable across years and files | User-level split and overlap interpretation |
| PV-06 | Whether `data.zip` still exists outside this workspace and what it contained | Audit trail only; the archive is **not** required for the project |

## 6. Risks

| ID | Priority | Description | Action |
|---|---|---|---|
| R-003 | 🟠 P1 | Dataset provenance/licensing not verified; no local license or consent evidence | Owner must provide source/terms before any publication; keep private meanwhile |
| R-006 | 🟠 P1 | Annual cohorts differ sharply and earlier users almost all reappear in 2026 | P02.8/P03.5 report warm/cold coverage; avoid representative claims |
| R-007 | 🟠 P1 | Small 2022–2025 cohorts (107–135 users) make aggregate disclosure potentially identifying | Keep raw data private; publish only synthetic or thresholded aggregates; P07 release review |

R-003 and R-007 are release gates, not reasons to stop authorized local analysis. They block publication and any public demo that exposes row-level or unthresholded cohort data.

## 7. Owner decisions requested

1. Confirm the original source, extraction date and preparation method for the five files.
2. Confirm whether 2022–2025 are intentionally filtered heavy-listener cohorts.
3. Provide the applicable license/terms and consent basis, including Spotify-derived fields, or confirm that the data must remain private and non-redistributable.
4. Confirm the private/local-only handling and synthetic/thresholded public-demo policy.
5. Confirm that the extracted files remain the sole authorized baseline if the original archive is unavailable.

## 8. Reproduction

```bash
# File inventory and sizes (no row values)
ls -la data/raw

# Footer metadata only: created_by, format, row groups, key-value keys
.venv/bin/python - <<'PY'
from pathlib import Path
import pyarrow.parquet as pq
for path in sorted(Path("data/raw").glob("*.parquet")):
    md = pq.ParquetFile(path).metadata
    print(path.name, md.created_by, md.format_version, md.num_row_groups,
          sorted(k.decode("utf-8", "replace") for k in (md.metadata or {})))
PY

# Archive/license search (no hashing, no download)
find . -maxdepth 2 \( -iname '*.zip' -o -iname '*license*' -o -iname '*licence*' -o -iname '*provenance*' \)

# Username/host-path disclosure check (aggregate output only)
.venv/bin/python scripts/check_report_privacy.py
```

## 9. Limitations

- The review can establish what is locally present; it cannot recover missing external provenance.
- No external website, archive or repository was queried to “fill in” a license, because that would not prove the terms of this prepared extract.
- The username check tests project text outputs, not every possible external copy, screenshot or Git object.
- Short usernames are excluded from automated substring testing; architectural controls and code review are the mitigation.
- The 2026 file is partial (ends 2026-11-30) and is not directly comparable to full calendar years.
