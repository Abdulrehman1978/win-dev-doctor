"""Check that yq (YAML processor) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _yq_version() -> str | None:
    try:
        proc = subprocess.run(
            ["yq", "--version"],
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


class YqCheck(BaseCheck):
    id = "yq"
    name = "yq"
    category = "toolchain"
    description = "Check whether yq (YAML processor) is on PATH and report its version."
    order = 55

    def run(self) -> CheckResult:
        if not shutil.which("yq"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="yq is not installed or not on PATH (skipped)",
                fix_hint="Install yq with `winget install MikeFarah.yq`.",
            )

        version = _yq_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="yq is on PATH but `yq --version` could not be read",
                fix_hint="Run `yq --version` in a terminal to see the error, or reinstall yq.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"yq is installed ({version})",
        )
