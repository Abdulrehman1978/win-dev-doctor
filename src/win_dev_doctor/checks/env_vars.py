"""Check Windows developer environment variables for common pitfalls."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def inspect_dev_env(environ: dict[str, str] | None = None) -> tuple[list[str], list[str]]:
    """Inspect environment variables for broken temp dirs and Python/proxy conflicts.

    Returns `(warnings, info_notes)`.
    """
    env = os.environ if environ is None else environ
    warnings: list[str] = []
    notes: list[str] = []

    for var in ("TEMP", "TMP"):
        val = env.get(var, "").strip()
        if not val:
            warnings.append(f"{var} is unset")
        elif not Path(val).is_dir():
            warnings.append(f"{var} points to missing directory: {val}")

    for py_var in ("PYTHONHOME", "PYTHONPATH"):
        val = env.get(py_var, "").strip()
        if val:
            warnings.append(
                f"{py_var} is set globally ({val}) — can break isolated virtualenvs/uv"
            )

    proxy_vars = [
        k for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY") if env.get(k, "").strip()
    ]
    if proxy_vars:
        notes.append("Proxy env vars active: " + ", ".join(proxy_vars))

    return warnings, notes


class DevEnvVarsCheck(BaseCheck):
    id = "env"
    name = "Dev Env Variables"
    category = "environment"
    description = "Check TEMP/TMP validity, global PYTHONHOME/PYTHONPATH leaks, and proxy variables."
    order = 15

    def run(self) -> CheckResult:
        warnings, notes = inspect_dev_env()
        if warnings:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{len(warnings)} environment variable issue(s) found",
                details=warnings + notes,
                fix_hint=(
                    "Fix missing TEMP/TMP folders and avoid setting PYTHONHOME/PYTHONPATH globally."
                ),
            )

        summary = "TEMP/TMP valid; no global Python env leaks"
        if notes:
            summary += f" ({notes[0]})"
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=summary,
            details=notes,
        )
