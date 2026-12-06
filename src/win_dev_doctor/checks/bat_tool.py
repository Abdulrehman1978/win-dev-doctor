"""Check that bat (cat with syntax highlighting) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _bat_version() -> str | None:
    try:
        proc = subprocess.run(
            ["bat", "--version"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = (proc.stdout or proc.stderr).strip()
    return output.splitlines()[0] if output else None


class BatCheck(BaseCheck):
    id = "bat"
    name = "bat"
    category = "toolchain"
    description = "Check whether bat (cat with syntax highlighting) is on PATH and report its version."
    order = 51

    def run(self) -> CheckResult:
        if not shutil.which("bat"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="bat is not installed or not on PATH (skipped)",
                fix_hint="Install bat with `winget install sharkdp.bat`.",
            )

        version = _bat_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="bat is on PATH but `bat --version` could not be read",
                fix_hint="Run `bat --version` in a terminal to see the error, or reinstall bat.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"bat is installed ({version})",
        )
