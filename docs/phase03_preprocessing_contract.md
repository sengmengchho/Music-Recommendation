# Phase 03 preprocessing contract

Version 1 keeps a zero-based physical row index per source file. Assign lineage before any filtering and preserve it in every retained row and every reason-coded exclusion. The ordered pair `(source_file, source_row)` identifies a source event. The staged events use UTC Unix seconds and a timezone-aware UTC timestamp. User IDs and one usable recording ID are required. Source metadata and quality flags stay nullable. Usernames are omitted from the read projection and outputs.

Primary exclusion precedence is invalid timestamp, invalid user ID, missing or unusable recording identity, then confirmed exact duplicate. Optional metadata defects and source flags are recorded for review. Metadata-only candidates and eligible repeat events stay in the data unless stable event evidence supports an exclusion.

Use the existing WSL Python environment and owner-only storage outside the repository for row-level data. A completed run directory is published atomically after reconciliation. Partial runs stay in temporary storage and previously completed directories remain immutable. Aggregate comparison evidence can go under `reports/`.

The direct identifier comes from the row's valid MBID, or its namespaced MSID. Learned aliases are a separate artifact scoped to the permitted training window. A held-out row or a learned mapping must never rewrite the direct identifiers of training rows. The approved UTC cutoffs are in configs/data.yaml. The private splits-v1 manifest records source and artifact hashes, reconciliation and frozen test scoring.
