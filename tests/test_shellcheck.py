"""Tests for the ShellCheck check."""

from __future__ import annotations

from win_dev_doctor.checks import shellcheck
from win_dev_doctor.models import Status

VERSION = "0.10.0"
VERSION_OUTPUT = (
    "ShellCheck - shell script analysis tool\n"
    f"version: {VERSION}\n"
    "license: GNU General Public License, version 3\n"
    "website: https://www.shellcheck.net\n"
)


def test_missing_shellcheck_is_information(monkeypatch) -> None:
    monkeypatch.setattr(shellcheck.shutil, "which", lambda binary: None)

    result = shellcheck.ShellcheckCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_shellcheck_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(shellcheck.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(shellcheck, "_shellcheck_version", lambda: VERSION)

    result = shellcheck.ShellcheckCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(shellcheck.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(shellcheck, "_shellcheck_version", lambda: None)

    result = shellcheck.ShellcheckCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_parses_version_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = VERSION_OUTPUT
        stderr = ""

    monkeypatch.setattr(shellcheck.subprocess, "run", lambda *args, **kwargs: Proc())

    assert shellcheck._shellcheck_version() == VERSION


def test_version_falls_back_to_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"shellcheck {VERSION}\n"
        stderr = ""

    monkeypatch.setattr(shellcheck.subprocess, "run", lambda *args, **kwargs: Proc())

    assert shellcheck._shellcheck_version() == f"shellcheck {VERSION}"


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(shellcheck.subprocess, "run", lambda *args, **kwargs: Proc())

    assert shellcheck._shellcheck_version() is None


def test_version_is_none_when_shellcheck_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(shellcheck.subprocess, "run", fail)

    assert shellcheck._shellcheck_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "shellcheck" in {check.id for check in discover_checks()}
