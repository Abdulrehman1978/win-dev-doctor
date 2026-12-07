"""Report where Go stores downloaded modules and how much space they use."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from win_dev_doctor.checks.caches import directory_size, format_bytes
from win_dev_doctor.models import BaseCheck, CheckResult, Status


class GoModCacheCheck(BaseCheck):
    id = "gomodcache"
    name = "Go Module Cache"
    category = "disk"
    description = "Report the location and size of the Go module cache."
    order = 72

    def run(self) -> CheckResult:
        go = shutil.which("go")
        if not go:
            return CheckResult(self.id, self.name, self.category, Status.INFO, "Go is not on PATH (skipped)")

        try:
            proc = subprocess.run(
                [go, "env", "GOMODCACHE"], capture_output=True, text=True, timeout=3, check=True
            )
            location = proc.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            location = ""
        if not location:
            return CheckResult(
                self.id, self.name, self.category, Status.WARN, "Could not read GOMODCACHE from go env"
            )

        path = Path(location)
        if path.is_dir():
            status, usage = Status.OK, format_bytes(directory_size(path))
        elif path.exists():
            status, usage = Status.WARN, "not a directory"
        else:
            status, usage = Status.INFO, "0 B (directory not found)"
        return CheckResult(self.id, self.name, self.category, status, f"{path}: {usage}")
