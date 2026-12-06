"""Check that mkcert is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _mkcert_version() -> str | None:
    try:
        proc = subprocess.run(
            ["mkcert", "-version"],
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


class MkcertCheck(BaseCheck):
    id = "mkcert"
    name = "mkcert"
    category = "toolchain"
    description = "Check whether mkcert is on PATH and report its version."
    order = 53

    def run(self) -> CheckResult:
        if not shutil.which("mkcert"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="mkcert is not installed or not on PATH (skipped)",
                fix_hint=(
                    "If you use local HTTPS certificates, install mkcert with "
                    "`winget install FiloSottile.mkcert`."
                ),
            )

        version = _mkcert_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="mkcert is on PATH but `mkcert -version` could not be read",
                fix_hint="Run `mkcert -version` in a terminal to see the error, or reinstall mkcert.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"mkcert is installed ({version})",
        )
