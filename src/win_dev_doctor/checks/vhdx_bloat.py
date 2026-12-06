"""Detect oversized Docker Desktop and WSL2 VHDX virtual disks on Windows."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from win_dev_doctor.checks.caches import format_bytes
from win_dev_doctor.models import BaseCheck, CheckResult, Status

DEFAULT_WARN_BYTES = 20 * 1024**3  # 20 GiB


def find_vhdx_files(local_app_data: Path | None = None) -> list[tuple[Path, int]]:
    """Return (path, size_bytes) pairs for known Docker Desktop and WSL2 VHDX disks."""
    base = local_app_data
    if base is None:
        raw = os.environ.get("LOCALAPPDATA")
        base = Path(raw) if raw else (Path.home() / "AppData" / "Local")

    candidates: list[Path] = [
        base / "Docker" / "wsl" / "data" / "ext4.vhdx",
        base / "Docker" / "wsl" / "disk" / "docker_data.vhdx",
    ]
    packages_dir = base / "Packages"
    if packages_dir.is_dir():
        candidates.extend(packages_dir.glob("*/LocalState/ext4.vhdx"))

    found: list[tuple[Path, int]] = []
    seen: set[Path] = set()
    for path in candidates:
        resolved = path.resolve() if path.exists() else path
        if resolved in seen or not path.is_file():
            continue
        seen.add(resolved)
        try:
            found.append((path, path.stat().st_size))
        except OSError:
            continue
    return found


class VhdxBloatCheck(BaseCheck):
    id = "vhdx-bloat"
    name = "Docker & WSL2 VHDX Size"
    category = "disk"
    description = "Detect oversized Docker Desktop and WSL2 .vhdx virtual disks."
    order = 85

    def __init__(
        self,
        *,
        local_app_data: Path | None = None,
        warn_threshold_bytes: int = DEFAULT_WARN_BYTES,
    ) -> None:
        self._local_app_data = local_app_data
        self._warn_threshold_bytes = warn_threshold_bytes

    def run(self) -> CheckResult:
        if sys.platform != "win32" and self._local_app_data is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="VHDX disk-bloat check is Windows-only (skipped)",
            )

        disks = find_vhdx_files(self._local_app_data)
        if not disks:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="No Docker Desktop or WSL2 VHDX files found",
            )

        oversized = [(p, sz) for p, sz in disks if sz >= self._warn_threshold_bytes]
        total_bytes = sum(sz for _, sz in disks)
        details = [f"{p}: {format_bytes(sz)}" for p, sz in disks]

        if oversized:
            first_path = oversized[0][0]
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=(
                    f"{len(oversized)} oversized VHDX disk(s) found "
                    f"(total {format_bytes(total_bytes)})"
                ),
                details=details,
                fix_hint=(
                    f'Run `wsl --shutdown`, then compact in elevated PowerShell: '
                    f'Optimize-VHD -Path "{first_path}" -Mode Full '
                    f'(or `diskpart` -> `select vdisk file="{first_path}"` -> `compact vdisk` on Home).'
                ),
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"{len(disks)} VHDX disk(s) within threshold (total {format_bytes(total_bytes)})",
            details=details,
        )
