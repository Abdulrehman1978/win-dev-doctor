"""Check that delta (git-delta) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _delta_version() -> str | None:
    try:
        proc = subprocess.run(
            ["delta", "--version"],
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


class DeltaCheck(BaseCheck):
    id = "delta"
    name = "delta"
    category = "toolchain"
    description = "Check whether delta (git-delta) is on PATH and report its version."
    order = 52

    def run(self) -> CheckResult:
        if not shutil.which("delta"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="delta is not installed or not on PATH (skipped)",
                fix_hint="Install delta for readable git diffs with `winget install dandavison.delta`.",
            )

        version = _delta_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="delta is on PATH but `delta --version` could not be read",
                fix_hint="Run `delta --version` in a terminal to see the error, or reinstall delta.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"delta is installed ({version})",
        )
