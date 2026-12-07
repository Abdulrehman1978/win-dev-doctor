"""Report the global defaults Git uses for new branches and pulls."""

from __future__ import annotations

import shutil

from win_dev_doctor.checks.git_config import _git_config_get
from win_dev_doctor.models import BaseCheck, CheckResult, Status


class GitDefaultsCheck(BaseCheck):
    id = "git-defaults"
    name = "Git Branch and Pull Defaults"
    category = "toolchain"
    description = "Report the global init.defaultBranch and pull.rebase settings."
    order = 40

    def run(self) -> CheckResult:
        if not shutil.which("git"):
            return CheckResult(self.id, self.name, self.category, Status.INFO, "Git is not on PATH (skipped)")

        status = Status.OK
        settings = []
        for key in ("init.defaultBranch", "pull.rebase"):
            value = _git_config_get(key)
            if value is None:
                status = Status.INFO
                value = "(not set or unavailable)"
            elif value == "":
                value = "(empty value)"
            settings.append(f"{key}={value}")
        return CheckResult(self.id, self.name, self.category, status, ", ".join(settings))
