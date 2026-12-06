"""Check that ngrok is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _ngrok_version() -> str | None:
    try:
        proc = subprocess.run(
            ["ngrok", "version"],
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


class NgrokCheck(BaseCheck):
    id = "ngrok"
    name = "ngrok"
    category = "toolchain"
    description = "Check whether ngrok is on PATH and report its version."
    order = 53

    def run(self) -> CheckResult:
        if not shutil.which("ngrok"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="ngrok is not installed or not on PATH (skipped)",
                fix_hint="Install ngrok with `winget install Ngrok.Ngrok`.",
            )

        version = _ngrok_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="ngrok is on PATH but `ngrok version` could not be read",
                fix_hint="Run `ngrok version` in a terminal to see the error, or reinstall ngrok.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"ngrok is installed ({version})",
        )
