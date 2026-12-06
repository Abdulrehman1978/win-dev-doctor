"""Check that bandwhich (terminal bandwidth monitor) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _bandwhich_version() -> str | None:
    try:
        proc = subprocess.run(
            ["bandwhich", "--version"],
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


class BandwhichCheck(BaseCheck):
    id = "bandwhich"
    name = "bandwhich"
    category = "toolchain"
    description = "Check whether bandwhich (terminal bandwidth monitor) is on PATH and report its version."
    order = 61

    def run(self) -> CheckResult:
        if not shutil.which("bandwhich"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="bandwhich is not installed or not on PATH (skipped)",
                fix_hint="Install bandwhich with `scoop install bandwhich` (or `cargo install bandwhich`).",
            )

        version = _bandwhich_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="bandwhich is on PATH but `bandwhich --version` could not be read",
                fix_hint="Run `bandwhich --version` in a terminal to see the error, or reinstall bandwhich.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"bandwhich is installed ({version})",
        )
