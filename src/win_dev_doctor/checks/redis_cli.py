"""Check that the redis-cli command-line client is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _redis_cli_version() -> str | None:
    try:
        proc = subprocess.run(
            ["redis-cli", "--version"],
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


class RedisCliCheck(BaseCheck):
    id = "redis-cli"
    name = "Redis CLI"
    category = "toolchain"
    description = "Check whether the redis-cli command-line client is on PATH and report its version."
    order = 47

    def run(self) -> CheckResult:
        if not shutil.which("redis-cli"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="redis-cli is not installed or not on PATH (skipped)",
                fix_hint=(
                    "If you work with Redis, install a Windows build that ships redis-cli "
                    "(for example Memurai) or run redis-cli inside WSL."
                ),
            )

        version = _redis_cli_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="redis-cli is on PATH but `redis-cli --version` could not be read",
                fix_hint="Run `redis-cli --version` in a terminal to see the error, or reinstall redis-cli.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"redis-cli is installed ({version})",
        )
