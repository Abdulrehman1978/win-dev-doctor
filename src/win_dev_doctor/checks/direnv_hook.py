"""Check that direnv is on PATH and report its version."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _direnv_version() -> str | None:
    """Return the first line of `direnv version`, or None when it fails."""
    try:
        proc = subprocess.run(
            ["direnv", "version"],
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


class DirenvHookCheck(BaseCheck):
    id = "direnv-hook"
    name = "direnv"
    category = "toolchain"
    description = "Check whether direnv is on PATH and report its version."
    order = 62

    def run(self) -> CheckResult:
        if not shutil.which("direnv"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="direnv is not installed or not on PATH (skipped)",
                fix_hint="Install direnv and ensure it is available on PATH.",
            )

        version = _direnv_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="direnv is on PATH but `direnv version` could not be read",
                fix_hint="Run `direnv version` in a terminal to see the error, or reinstall direnv.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"direnv is installed ({version})",
        )
