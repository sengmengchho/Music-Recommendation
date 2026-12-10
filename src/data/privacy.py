"""Read-only privacy checks for Phase 02 governance (P02.7).

The checks read the ``user_name`` column only to build an exact set of names,
then look for those names in project text outputs. Names are never printed or
written to evidence; only aggregate counts and relative file paths are kept.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterator, Sequence

from src.data.load import AuditSettings, SourceFile, iter_audit_batches

__all__ = [
    "HOST_PATH_PATTERNS",
    "TextPrivacyScan",
    "UserNameProfile",
    "profile_user_names",
    "scan_host_paths",
    "scan_text_files",
]

HOST_PATH_PATTERNS = (
    re.compile(r"[A-Za-z]:\\"),
    re.compile(r"/mnt/[a-z]/"),
    re.compile(r"/home/[A-Za-z0-9._-]+"),
    re.compile(r"github\.com/[A-Za-z0-9._-]+"),
)


@dataclass(frozen=True)
class UserNameProfile:
    """Aggregate shape of the raw user-name set without exposing values."""

    total_names: int
    short_names: int
    long_names: int
    min_length: int
    max_length: int
    min_checked_length: int


@dataclass(frozen=True)
class TextPrivacyScan:
    """Aggregate result of scanning text outputs for exact terms."""

    files_scanned: int
    files_with_name_matches: int
    name_matches: int
    files_with_host_paths: int
    host_path_matches: int
    matched_files: tuple[str, ...]


def profile_user_names(
    sources: Sequence[SourceFile],
    settings: AuditSettings,
    *,
    min_checked_length: int = 12,
) -> tuple[UserNameProfile, frozenset[str]]:
    """Collect exact non-empty user names and return aggregate shape plus set."""
    if not sources:
        raise ValueError("sources must not be empty")
    names: set[str] = set()
    for source in sources:
        for batch in iter_audit_batches(source, settings, columns=("user_name",)):
            for value in batch.column("user_name").to_pylist():
                if value is not None and value.strip() != "":
                    names.add(value)
    if not names:
        return (
            UserNameProfile(
                total_names=0,
                short_names=0,
                long_names=0,
                min_length=0,
                max_length=0,
                min_checked_length=min_checked_length,
            ),
            frozenset(),
        )
    lengths = [len(value) for value in names]
    long_names = frozenset(value for value in names if len(value) >= min_checked_length)
    return (
        UserNameProfile(
            total_names=len(names),
            short_names=sum(1 for length in lengths if length < min_checked_length),
            long_names=len(long_names),
            min_length=min(lengths),
            max_length=max(lengths),
            min_checked_length=min_checked_length,
        ),
        long_names,
    )


def _json_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _json_strings(item)
    elif isinstance(value, dict):
        yield from value
        for item in value.values():
            yield from _json_strings(item)


def scan_text_files(
    paths: Sequence[Path],
    names: frozenset[str],
    *,
    root: Path | None = None,
) -> TextPrivacyScan:
    """Scan text files for exact long-name and host-path matches.

    Only relative paths are reported. Short names are excluded by the caller
    because exact-substring matching on two- or three-character strings is not
    a reliable disclosure test.
    """
    files_scanned = 0
    files_with_name_matches = 0
    name_matches = 0
    files_with_host_paths = 0
    host_path_matches = 0
    matched_files: list[str] = []
    for path in paths:
        if not path.is_file():
            continue
        files_scanned += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        if path.suffix == ".ipynb":
            # Decode JSON escapes before searching for paths and names in notebook cells.
            text = "\n".join(_json_strings(json.loads(text)))
        file_matches = sum(1 for name in names if name in text)
        path_hosts = sum(len(pattern.findall(text)) for pattern in HOST_PATH_PATTERNS)
        name_matches += file_matches
        host_path_matches += path_hosts
        if file_matches:
            files_with_name_matches += 1
        if path_hosts:
            files_with_host_paths += 1
        if file_matches or path_hosts:
            try:
                matched_files.append(str(path.relative_to(root)) if root else path.name)
            except ValueError:
                matched_files.append(path.name)
    return TextPrivacyScan(
        files_scanned=files_scanned,
        files_with_name_matches=files_with_name_matches,
        name_matches=name_matches,
        files_with_host_paths=files_with_host_paths,
        host_path_matches=host_path_matches,
        matched_files=tuple(matched_files),
    )


def scan_host_paths(paths: Sequence[Path], *, root: Path | None = None) -> TextPrivacyScan:
    """Convenience wrapper for host-path-only scans."""
    return scan_text_files(paths, frozenset(), root=root)
