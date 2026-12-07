"""Check the Windows Python launcher and Store alias shadowing."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _python_launcher_versions(executable: str) -> list[str] | None:
    try:
        proc = subprocess.run(
            [executable, "-0p"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    if proc.returncode != 0:
        return None
    lines = (proc.stdout or proc.stderr or "").splitlines()
    versions = [line.strip() for line in lines if "python.exe" in line.casefold()]
    return versions or None


def _is_store_stub(executable: str) -> bool:
    parts = executable.replace("\\", "/").casefold().split("/")
    return "windowsapps" in parts


def _real_python_after_store_stub(store_stub: str, search_path: str) -> str | None:
    stub_directory = os.path.normcase(os.path.abspath(os.path.dirname(store_stub))).casefold()
    passed_stub = False
    for entry in search_path.split(os.pathsep):
        entry = entry.strip().strip('"')
        if not entry:
            continue
        normalized_entry = os.path.normcase(os.path.abspath(entry)).casefold()
        if not passed_stub:
            if normalized_entry == stub_directory:
                passed_stub = True
            continue
        candidate = Path(entry) / "python.exe"
        if candidate.is_file() and not _is_store_stub(str(candidate)):
            return str(candidate)
    return None


class PythonLauncherCheck(BaseCheck):
    id = "python-launcher"
    name = "Python Launcher"
    category = "toolchain"
    description = "Check the Windows Python launcher and detect a Store alias shadowing Python on PATH."
    order = 48

    def run(self) -> CheckResult:
        if sys.platform != "win32":
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Skipped (Windows-only)",
            )

        launcher = shutil.which("py")
        python = shutil.which("python")
        versions = _python_launcher_versions(launcher) if launcher else None
        shadowed_python = None
        if python and _is_store_stub(python):
            shadowed_python = _real_python_after_store_stub(python, os.environ.get("PATH", ""))

        if shadowed_python:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="The Microsoft Store Python alias shadows a Python install later on PATH",
                details=[f"Store alias: {python}", f"Python install: {shadowed_python}"] + (versions or []),
                fix_hint=(
                    "Move the real Python install earlier in PATH, or turn off the "
                    "`python.exe` App execution alias in Windows Settings."
                ),
            )

        if not launcher:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Python launcher `py` is not installed or not on PATH (skipped)",
                fix_hint="Install Python from python.org to get the `py` launcher.",
            )

        if versions is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="Python launcher is on PATH but `py -0p` could not be read",
                fix_hint="Run `py -0p` in a terminal to inspect registered Python installs.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"Python launcher found ({len(versions)} registered install(s))",
            details=versions,
        )
