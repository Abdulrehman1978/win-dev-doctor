"""Discover, measure, and safely clean Windows developer package caches."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status


@dataclass(slots=True)
class CacheTarget:
    """A known developer cache directory."""

    id: str
    name: str
    path: Path
    size_bytes: int = 0


def format_bytes(num_bytes: int) -> str:
    """Format byte count into human-readable units."""
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return f"{num_bytes} B"


def directory_size(path: Path) -> int:
    """Fast, symlink-safe recursive directory size calculation."""
    total = 0
    stack: list[Path] = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                        elif entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def _candidate_cache_dirs() -> list[tuple[str, str, Path]]:
    home = Path.home()
    local_app = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    roaming_app = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))

    return [
        ("pip", "pip cache", local_app / "pip" / "Cache"),
        ("uv", "uv cache", local_app / "uv" / "cache"),
        ("npm", "npm cache", local_app / "npm-cache"),
        ("npm-roaming", "npm cache (Roaming)", roaming_app / "npm-cache"),
        ("pnpm", "pnpm store", local_app / "pnpm" / "store"),
        ("yarn", "Yarn cache", local_app / "Yarn" / "Cache"),
        ("cargo", "Cargo registry cache", home / ".cargo" / "registry" / "cache"),
        ("ruff", "Ruff cache", local_app / "ruff"),
        ("mypy", "mypy cache", home / ".mypy_cache"),
        ("nuget", "NuGet HTTP cache", local_app / "NuGet" / "v3-cache"),
        ("gradle", "Gradle cache", home / ".gradle" / "caches"),
    ]


def scan_caches(candidates: list[tuple[str, str, Path]] | None = None) -> list[CacheTarget]:
    """Scan existing developer cache directories and calculate their sizes."""
    targets: list[CacheTarget] = []
    seen_paths: set[str] = set()

    for cache_id, name, path in candidates or _candidate_cache_dirs():
        norm = os.path.normcase(os.path.normpath(str(path)))
        if norm in seen_paths or not path.exists() or not path.is_dir():
            continue
        seen_paths.add(norm)
        size = directory_size(path)
        if size > 0:
            targets.append(CacheTarget(id=cache_id, name=name, path=path, size_bytes=size))

    targets.sort(key=lambda t: t.size_bytes, reverse=True)
    return targets


def clean_cache_dir(path: Path) -> tuple[int, int]:
    """Delete contents of a cache directory safely.

    Returns `(reclaimed_bytes, failed_items)`.
    """
    if not path.exists() or not path.is_dir():
        return (0, 0)

    before = directory_size(path)
    failed = 0

    for child in list(path.iterdir()):
        try:
            if child.is_symlink() or child.is_file():
                child.unlink(missing_ok=True)
            elif child.is_dir():
                shutil.rmtree(child)
        except OSError:
            failed += 1

    after = directory_size(path)
    reclaimed = max(0, before - after)
    return (reclaimed, failed)


class DevCachesCheck(BaseCheck):
    id = "caches"
    name = "Developer Caches"
    category = "disk"
    description = "Measure reclaimable space in pip, uv, npm, pnpm, cargo, gradle, and ruff caches."
    order = 70

    def run(self) -> CheckResult:
        caches = scan_caches()
        if not caches:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary="No large developer caches found",
            )

        total = sum(c.size_bytes for c in caches)
        details = [f"{c.name} ({c.id}): {format_bytes(c.size_bytes)} — {c.path}" for c in caches[:6]]
        # Warn if caches exceed 2 GB
        status = Status.WARN if total >= 2 * 1024**3 else Status.INFO
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=status,
            summary=f"{format_bytes(total)} across {len(caches)} cache folder(s)",
            details=details,
            fix_hint="Run `wdd clean --dry-run` to preview or `wdd clean` to reclaim space.",
        )
