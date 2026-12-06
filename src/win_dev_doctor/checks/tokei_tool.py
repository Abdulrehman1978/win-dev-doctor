"""Check that tokei (code statistics) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _tokei_version() -> str | None:
    try:
        proc = subprocess.run(
            ["tokei", "--version"],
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


class TokeiCheck(BaseCheck):
    id = "tokei"
    name = "tokei"
    category = "toolchain"
    description = "Check whether tokei (code statistics) is on PATH and report its version."
    order = 58

    def run(self) -> CheckResult:
        if not shutil.which("tokei"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="tokei is not installed or not on PATH (skipped)",
                fix_hint="Install tokei for code statistics with `winget install XAMPPRocky.Tokei`.",
            )

        version = _tokei_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="tokei is on PATH but `tokei --version` could not be read",
                fix_hint="Run `tokei --version` in a terminal to see the error, or reinstall tokei.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"tokei is installed ({version})",
        )
