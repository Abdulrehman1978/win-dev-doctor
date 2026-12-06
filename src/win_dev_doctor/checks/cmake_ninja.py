"""Report versions of CMake and Ninja available on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


class CMakeNinjaCheck(BaseCheck):
    id = "cmake-ninja"
    name = "CMake and Ninja"
    category = "toolchain"
    description = "Detect CMake and Ninja on PATH and report their versions."
    order = 34

    def run(self) -> CheckResult:
        reports: list[str] = []
        status = Status.INFO
        for tool in ("cmake", "ninja"):
            executable = shutil.which(tool)
            if not executable:
                reports.append(f"{tool}: not on PATH")
                continue

            try:
                proc = subprocess.run(
                    [executable, "--version"], capture_output=True, text=True, timeout=3, check=True
                )
                version = (proc.stdout or proc.stderr).strip().splitlines()
            except (OSError, subprocess.SubprocessError):
                version = []

            if version:
                reports.append(f"{tool}: {version[0]}")
                if status is Status.INFO:
                    status = Status.OK
            else:
                reports.append(f"{tool}: could not read version")
                status = Status.WARN

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=status,
            summary="; ".join(reports),
        )
