"""Check the Elixir and Mix toolchain on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status

_INSTALL_HINT = (
    "Install Elixir (and Erlang/OTP) from https://elixir-lang.org/install.html "
    "and ensure `elixir` and `mix` are on PATH."
)


def _extract_version_line(output: str, prefix: str) -> str | None:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        return None
    for line in lines:
        if line.lower().startswith(prefix.lower()):
            return line
    return lines[0]


def _tool_version(executable: str, prefix: str) -> str | None:
    try:
        proc = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = (proc.stdout or proc.stderr).strip()
    return _extract_version_line(output, prefix)


class ElixirCheck(BaseCheck):
    id = "elixir"
    name = "Elixir & Mix"
    category = "toolchain"
    description = "Detect Elixir and Mix on PATH and report their versions."
    order = 38

    def _result(
        self,
        status: Status,
        summary: str,
        details: list[str] | None = None,
        fix_hint: str | None = None,
    ) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=status,
            summary=summary,
            details=details or [],
            fix_hint=fix_hint,
        )

    def run(self) -> CheckResult:
        elixir_path = shutil.which("elixir")
        mix_path = shutil.which("mix")

        if elixir_path is None and mix_path is None:
            return self._result(
                Status.INFO,
                "Elixir is not installed or not on PATH (skipped)",
                fix_hint=_INSTALL_HINT,
            )

        if elixir_path is None or mix_path is None:
            missing = "mix" if elixir_path is not None else "elixir"
            return self._result(
                Status.WARN,
                f"`{missing}` was not found on PATH (incomplete Elixir toolchain)",
                fix_hint=(
                    "Reinstall Elixir from https://elixir-lang.org/install.html "
                    "so both `elixir` and `mix` are on PATH."
                ),
            )

        elixir_version = _tool_version(elixir_path, "Elixir ")
        mix_version = _tool_version(mix_path, "Mix ")
        if elixir_version is None or mix_version is None:
            return self._result(
                Status.WARN,
                "elixir/mix were found but their versions could not be read",
                fix_hint=(
                    "Run `elixir --version` and `mix --version` in a terminal "
                    "to inspect the installation."
                ),
            )

        return self._result(
            Status.OK,
            f"{elixir_version}; {mix_version}",
            details=[
                elixir_version,
                mix_version,
                f"elixir: {elixir_path}",
                f"mix: {mix_path}",
            ],
        )
