"""Audit common developer dotfiles (.npmrc, .pypirc, .netrc) for plaintext tokens."""

from __future__ import annotations

import re
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

_NPMRC_RE = re.compile(r"^[^#;\n]*?(?:_authToken|_auth)\s*=\s*(.+)$", re.IGNORECASE)
_PYPIRC_RE = re.compile(r"^[^#;\n]*?\bpassword\s*[:=]\s*(.+)$", re.IGNORECASE)
_NETRC_RE = re.compile(r"\bpassword\s+(\S+)", re.IGNORECASE)


def _is_env_placeholder(value: str) -> bool:
    cleaned = value.strip().strip("\"'")
    if not cleaned:
        return True
    return cleaned.startswith("${") and cleaned.endswith("}")


def scan_dotfiles_for_secrets(home: Path | None = None) -> tuple[list[Path], list[str]]:
    """Scan .npmrc, .pypirc, and .netrc under home for plaintext secrets without exposing values."""
    base = home or Path.home()
    checked: list[Path] = []
    findings: list[str] = []

    specs: tuple[tuple[str, re.Pattern[str], str], ...] = (
        (".npmrc", _NPMRC_RE, "npm auth token"),
        (".pypirc", _PYPIRC_RE, "PyPI password/token"),
        (".netrc", _NETRC_RE, "netrc password"),
    )
    for filename, pattern, label in specs:
        target = base / filename
        if not target.is_file():
            continue
        checked.append(target)
        try:
            text = target.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", ";")):
                continue
            match = pattern.search(stripped)
            if match and not _is_env_placeholder(match.group(1)):
                findings.append(f"{filename}:{lineno} contains a plaintext {label}")
    return checked, findings


class DotfilesSecretsCheck(BaseCheck):
    id = "dotfiles-secrets"
    name = "Dotfiles Secret Audit"
    category = "security"
    description = "Audit .npmrc, .pypirc, and .netrc for plaintext tokens or passwords."
    order = 95

    def run(self) -> CheckResult:
        checked, findings = scan_dotfiles_for_secrets()
        if not checked:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="No .npmrc, .pypirc, or .netrc files found in home directory",
            )

        if findings:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"Found {len(findings)} plaintext credential(s) in dev dotfiles",
                details=findings,
                fix_hint=(
                    "Use environment variable placeholders (e.g. ${NPM_TOKEN}), OS keychain/keyring, "
                    "or Trusted Publishing instead of plaintext tokens."
                ),
            )

        names = ", ".join(p.name for p in checked)
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"Checked {names}; no plaintext tokens detected",
        )
