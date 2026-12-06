"""Check that fd (fd-find) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _fd_version() -> str | None:
    try:
        proc = subprocess.run(
            ["fd", "--version"],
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


class FdCheck(BaseCheck):
    id = "fd"
    name = "fd"
    category = "toolchain"
    description = "Check whether fd (fd-find) is on PATH and report its version."
    order = 43

    def run(self) -> CheckResult:
        if not shutil.which("fd"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="fd is not installed or not on PATH (skipped)",
                fix_hint="Install fd for fast file search with `winget install sharkdp.fd`.",
            )

        version = _fd_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="fd is on PATH but `fd --version` could not be read",
                fix_hint="Run `fd --version` in a terminal to see the error, or reinstall fd.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"fd is installed ({version})",
        )
