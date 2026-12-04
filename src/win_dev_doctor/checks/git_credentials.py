"""Check the Git credential helper that stores the passwords of pushes and fetches."""

from __future__ import annotations

import shutil

# One reader of the global git config, so this check and the `git` check cannot
# disagree about what is set.
from win_dev_doctor.checks.git_config import _git_config_get
from win_dev_doctor.models import BaseCheck, CheckResult, Status

# Git Credential Manager is the helper Git for Windows installs and the one the
# Windows builds answer to; `manager-core` is its name before 2.0.3, and an
# older machine may still carry it.
MANAGED_HELPERS: tuple[str, ...] = ("manager", "manager-core", "wincred", "dpapi")


class GitCredentialsCheck(BaseCheck):
    id = "git-cred"
    name = "Git Credential Helper"
    category = "toolchain"
    description = "Check that a global git credential.helper stores the passwords of remotes."
    order = 45

    def run(self) -> CheckResult:
        if not shutil.which("git"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="git is not in PATH (skipped)",
                fix_hint="Install Git via `winget install Git.Git`.",
            )

        helper = _git_config_get("credential.helper")

        if not helper:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="No global git credential.helper is set",
                details=[
                    "Without a helper, git asks for the password of every push and fetch, or fails when no "
                    "terminal can ask (a script, a task of CI, an editor's git panel)."
                ],
                fix_hint="git config --global credential.helper manager",
            )

        name = helper.split()[0] if helper.split() else helper
        if name == "store":
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="credential.helper is `store`, which keeps the passwords in plain text",
                details=[
                    f"credential.helper = {helper}",
                    "`store` writes each password to a file in the home folder.",
                ],
                fix_hint="git config --global credential.helper manager",
            )

        if name in MANAGED_HELPERS:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary=f"credential.helper = {helper}",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.INFO,
            summary=f"credential.helper = {helper}",
            details=["Not one of the helpers Windows ships; fine if it is the one you installed on purpose."],
        )
