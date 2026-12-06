"""Windows User PATH character length check."""

from __future__ import annotations

import os

from win_dev_doctor.models import BaseCheck, CheckResult, Status

WARN_THRESHOLD = 1800


def get_path_length(path_env: str | None = None) -> int:
    """Return the character length of the PATH environment string."""
    raw = os.environ.get("PATH", "") if path_env is None else path_env
    return len(raw)


class PathLengthCheck(BaseCheck):
    id = "path-length"
    name = "PATH Length"
    category = "environment"
    description = "Warn if PATH approaches legacy Windows character length limits (> 1800 chars)."
    order = 15

    def __init__(self, threshold: int = WARN_THRESHOLD) -> None:
        self.threshold = threshold

    def run(self) -> CheckResult:
        length = get_path_length()
        if length <= self.threshold:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary=f"PATH length is {length} chars (threshold: {self.threshold})",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.WARN,
            summary=f"PATH length is {length} chars (exceeds {self.threshold} chars)",
            details=[
                "Long PATH strings can cause truncation or tool failures in legacy Windows shells/APIs.",
            ],
            fix_hint=(
                "Remove obsolete or duplicate entries from User/System PATH or consolidate "
                "tool directories under shorter paths."
            ),
        )