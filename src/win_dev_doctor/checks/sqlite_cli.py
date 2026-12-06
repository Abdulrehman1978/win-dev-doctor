"""Check that the sqlite3 command-line shell is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _sqlite_version() -> str | None:
    try:
        proc = subprocess.run(
            ["sqlite3", "--version"],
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


class SqliteCliCheck(BaseCheck):
    id = "sqlite3"
    name = "SQLite CLI"
    category = "toolchain"
    description = "Check whether the sqlite3 command-line shell is on PATH and report its version."
    order = 46

    def run(self) -> CheckResult:
        if not shutil.which("sqlite3"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="sqlite3 is not installed or not on PATH (skipped)",
                fix_hint=(
                    "Install it with `winget install SQLite.SQLite` "
                    "if you inspect SQLite databases from the terminal."
                ),
            )

        version = _sqlite_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="sqlite3 is on PATH but `sqlite3 --version` could not be read",
                fix_hint="Run `sqlite3 --version` in a terminal to see the error, or reinstall sqlite3.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"sqlite3 is installed ({version})",
        )
