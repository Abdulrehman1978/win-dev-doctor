"""Check that sd (find and replace) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _sd_version() -> str | None:
    try:
        proc = subprocess.run(
            ["sd", "--version"],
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


class SdCheck(BaseCheck):
    id = "sd"
    name = "sd"
    category = "toolchain"
    description = "Check whether sd (find and replace) is on PATH and report its version."
    order = 56

    def run(self) -> CheckResult:
        if not shutil.which("sd"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="sd is not installed or not on PATH (skipped)",
                fix_hint="Install sd for find-and-replace with `winget install chmln.sd`.",
            )

        version = _sd_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="sd is on PATH but `sd --version` could not be read",
                fix_hint="Run `sd --version` in a terminal to see the error, or reinstall sd.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"sd is installed ({version})",
        )
