"""Check Windows Developer Mode and non-admin symlink creation support."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def is_developer_mode_enabled() -> bool | None:
    """Check if Windows Developer Mode is enabled in registry."""
    if sys.platform != "win32":
        return None
    try:
        import winreg

        key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "AllowDevelopmentWithoutDevLicense")
            return bool(value == 1)
    except OSError:
        return False


def can_create_symlinks() -> bool:
    """Test creating a symlink in a temporary directory."""
    try:
        with tempfile.TemporaryDirectory(prefix="wdd-sym-") as tmp:
            target = Path(tmp) / "target.txt"
            link = Path(tmp) / "link.txt"
            target.write_text("ok", encoding="utf-8")
            os.symlink(target, link)
            return link.is_symlink()
    except OSError:
        return False


class SymlinksCheck(BaseCheck):
    id = "symlinks"
    name = "Developer Mode & Symlinks"
    category = "windows"
    description = "Verify non-admin symlink creation (required by pnpm, uv, git, and monorepos)."
    order = 25

    def run(self) -> CheckResult:
        dev_mode = is_developer_mode_enabled()
        symlink_ok = can_create_symlinks()

        if symlink_ok:
            extra = "Developer Mode ON" if dev_mode else "symlink privilege granted"
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary=f"Symlinks work without elevation ({extra})",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.WARN,
            summary="Cannot create symlinks without Admin (Developer Mode is OFF)",
            fix_hint="Enable Settings -> System -> For developers -> Developer Mode.",
        )
