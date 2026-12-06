"""Check that hyperfine (benchmarking) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _hyperfine_version() -> str | None:
    try:
        proc = subprocess.run(
            ["hyperfine", "--version"],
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


class HyperfineCheck(BaseCheck):
    id = "hyperfine"
    name = "hyperfine"
    category = "toolchain"
    description = "Check whether hyperfine (benchmarking) is on PATH and report its version."
    order = 57

    def run(self) -> CheckResult:
        if not shutil.which("hyperfine"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="hyperfine is not installed or not on PATH (skipped)",
                fix_hint="Install hyperfine for benchmarking with `winget install sharkdp.hyperfine`.",
            )

        version = _hyperfine_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="hyperfine is on PATH but `hyperfine --version` could not be read",
                fix_hint="Run `hyperfine --version` in a terminal to see the error, or reinstall hyperfine.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"hyperfine is installed ({version})",
        )
