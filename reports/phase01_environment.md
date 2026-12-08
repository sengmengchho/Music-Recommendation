# Phase 01 — Environment inventory (P01.1)

**Date/time:** 2026-12-06 18:56 +07:00  
**Scope:** P01.1 workspace, OS, interpreter, CPU/RAM/disk, Git and existing-file inspection. Read-only checks; no Phase 02 work.

## Authorization and constraints

- The owner approved Phase 00 and authorized Phase 01 on 2026-12-06.
- Use Python 3.12.9 and the currently selected free OpenCode model (`opencode/deepseek-v4.1-flash-free`).
- Do not pin the model and do not perform Git garbage collection.
- Do not modify, delete or recreate the five authorized Parquet files. Do not create or download `data.zip`.

## Workspace

| Item | Observed value |
|---|---|
| Project directory | `<project-root>` (host-specific path redacted) |
| Git root | `<workspace-root>` (host-specific path redacted) |
| Branch | `TP` |
| HEAD | `6d06618a` (`update`) |
| Remote | `origin` → account-bearing URL redacted for privacy |
| Git status | Only pre-existing modified submodule `../musicmatch-ai`; no project files modified |
| Existing project files | `README.md`, `Plan.md`, `Tracking.md`, `UPDATE.md`, `AGENTS.md`, `opencode.json`, `.gitignore`, `.opencode/agents/reviewer.md` |
| Existing data | Five authorized Parquet files in `data/raw/` (read-only baseline) |
| Missing planned structure | `configs/`, `src/`, `scripts/`, `app/`, `tests/`, `docs/`, `notebooks/`, `reports/` (except this report), `requirements.txt`, `pyproject.toml`, `.venv` |

## Operating system and hardware

| Item | Observed value |
|---|---|
| OS | Microsoft Windows 11 Home Single Language, version 10.0.26300, 64-bit |
| CPU | AMD Ryzen 7 6800HS with Radeon Graphics |
| CPU cores / logical processors | 8 / 16 |
| Total visible RAM | 16,003,904 KB (~15.26 GiB) |
| Free physical RAM at inspection | 3,581,140 KB (~3.42 GiB) |
| C: used / free | 265,213,693,952 / 30,454,325,248 bytes (~28.4 GiB free) |
| D: used / free | 75,309,092,864 / 139,438,219,264 bytes (~129.9 GiB free) |

## Python and packages

| Item | Observed value |
|---|---|
| Selected interpreter | `<host-python-3.12>` (host path redacted) |
| Python version | 3.12.9 (64-bit, MSC v.1942) |
| pip | 26.2.1 |
| Platform | Windows-11-10.0.26300-SP0 |

The global Python 3.12 installation already has `pandas`, `numpy`, `matplotlib` and `jupyter`, but not `pyarrow`, `scipy`, `scikit-learn`, `implicit`, `streamlit`, `PyYAML`, `joblib` or `pytest`. A project-local `.venv` will isolate and pin the full stack.

## Risks and conflicts

| Risk | Evidence | Action |
|---|---|---|
| Low free RAM | ~3.42 GiB free of ~15.26 GiB at inspection | Keep CPU-first, batched and sparse; measure memory in P02 and before model training. Do not assume the full dataset fits in memory. |
| Python dependency coverage | Global Python 3.12 lacks several planned packages | Create the isolated `.venv` with Python 3.12.9 and install pinned dependencies in P01.3–P01.4. |
| Raw-data privacy | Listener histories are present locally | Do not print raw values, usernames or histories into logs/reports; manifest records metadata and hashes only. |
| Git history | Raw Parquet files were previously tracked | Raw files remain untracked/ignored; no Git GC is authorized. Do not push without owner review. |
| OpenCode version | Installed 2.4.5, not 2.4.3 | Config loads under 2.4.5; exact 2.4.3 compatibility is not claimed. |
| Model selection | No project-level model pin | Current session uses the owner-selected free model; pinning is explicitly deferred. |

## P01.1 result

🟢 **VERIFIED** — workspace, OS, hardware, interpreter, Git state and existing files inspected; risks documented. No project files or raw data were modified.
