"""Check that the jq JSON processor is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _jq_version() -> str | None:
    try:
        proc = subprocess.run(
            ["jq", "--version"],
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


class JqCheck(BaseCheck):
    id = "jq"
    name = "jq"
    category = "toolchain"
    description = "Check whether the jq JSON processor is on PATH and report its version."
    order = 48

    def run(self) -> CheckResult:
        if not shutil.which("jq"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="jq is not installed or not on PATH (skipped)",
                fix_hint="If you work with JSON in scripts, install jq with `winget install jqlang.jq`.",
            )

        version = _jq_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="jq is on PATH but `jq --version` could not be read",
                fix_hint="Run `jq --version` in a terminal to see the error, or reinstall jq.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"jq is installed ({version})",
        )
