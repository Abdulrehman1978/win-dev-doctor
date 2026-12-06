"""Check that ShellCheck is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _shellcheck_version() -> str | None:
    try:
        proc = subprocess.run(
            ["shellcheck", "--version"],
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
    if not output:
        return None
    for line in output.splitlines():
        if line.lower().startswith("version:"):
            version = line.split(":", 1)[1].strip()
            if version:
                return version
    return output.splitlines()[0]


class ShellcheckCheck(BaseCheck):
    id = "shellcheck"
    name = "ShellCheck"
    category = "toolchain"
    description = "Check whether ShellCheck is on PATH and report its version."
    order = 55

    def run(self) -> CheckResult:
        if not shutil.which("shellcheck"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="shellcheck is not installed or not on PATH (skipped)",
                fix_hint=(
                    "Install ShellCheck to lint shell scripts with "
                    "`winget install koalaman.shellcheck`."
                ),
            )

        version = _shellcheck_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="shellcheck is on PATH but `shellcheck --version` could not be read",
                fix_hint=(
                    "Run `shellcheck --version` in a terminal to see the error, "
                    "or reinstall shellcheck."
                ),
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"shellcheck is installed ({version})",
        )
