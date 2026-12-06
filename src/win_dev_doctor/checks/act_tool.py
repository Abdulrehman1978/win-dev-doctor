"""Check that act (local GitHub Actions runner) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _act_version() -> str | None:
    try:
        proc = subprocess.run(
            ["act", "--version"],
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


class ActCheck(BaseCheck):
    id = "act"
    name = "act"
    category = "toolchain"
    description = "Check whether act (local GitHub Actions runner) is on PATH and report its version."
    order = 54

    def run(self) -> CheckResult:
        if not shutil.which("act"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="act is not installed or not on PATH (skipped)",
                fix_hint="Install act to run GitHub Actions locally with `winget install nektos.act`.",
            )

        version = _act_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="act is on PATH but `act --version` could not be read",
                fix_hint="Run `act --version` in a terminal to see the error, or reinstall act.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"act is installed ({version})",
        )
