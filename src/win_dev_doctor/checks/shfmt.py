"""Check that shfmt (shell formatter) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _shfmt_version() -> str | None:
    try:
        proc = subprocess.run(
            ["shfmt", "--version"],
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


class ShfmtCheck(BaseCheck):
    id = "shfmt"
    name = "shfmt"
    category = "toolchain"
    description = "Check whether shfmt (shell formatter) is on PATH and report its version."
    order = 55

    def run(self) -> CheckResult:
        if not shutil.which("shfmt"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="shfmt is not installed or not on PATH (skipped)",
                fix_hint="Install shfmt with `winget install mvdan.shfmt`.",
            )

        version = _shfmt_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="shfmt is on PATH but `shfmt --version` could not be read",
                fix_hint="Run `shfmt --version` in a terminal to see the error, or reinstall shfmt.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"shfmt is installed ({version})",
        )
