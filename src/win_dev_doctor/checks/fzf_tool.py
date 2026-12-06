"""Check that fzf (fuzzy finder) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _fzf_version() -> str | None:
    try:
        proc = subprocess.run(
            ["fzf", "--version"],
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


class FzfCheck(BaseCheck):
    id = "fzf"
    name = "fzf"
    category = "toolchain"
    description = "Check whether fzf (fuzzy finder) is on PATH and report its version."
    order = 44

    def run(self) -> CheckResult:
        if not shutil.which("fzf"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="fzf is not installed or not on PATH (skipped)",
                fix_hint="Install fzf for fuzzy finding with `winget install junegunn.fzf`.",
            )

        version = _fzf_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="fzf is on PATH but `fzf --version` could not be read",
                fix_hint="Run `fzf --version` in a terminal to see the error, or reinstall fzf.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"fzf is installed ({version})",
        )
