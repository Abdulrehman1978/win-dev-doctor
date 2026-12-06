"""Tests for the tokei check."""

from __future__ import annotations

from win_dev_doctor.checks import tokei_tool
from win_dev_doctor.models import Status

VERSION = "tokei 12.1.2"


def test_missing_tokei_is_information(monkeypatch) -> None:
    monkeypatch.setattr(tokei_tool.shutil, "which", lambda binary: None)

    result = tokei_tool.TokeiCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_tokei_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(tokei_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(tokei_tool, "_tokei_version", lambda: VERSION)

    result = tokei_tool.TokeiCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(tokei_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(tokei_tool, "_tokei_version", lambda: None)

    result = tokei_tool.TokeiCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(tokei_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert tokei_tool._tokei_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(tokei_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert tokei_tool._tokei_version() is None


def test_version_is_none_when_tokei_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(tokei_tool.subprocess, "run", fail)

    assert tokei_tool._tokei_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "tokei" in {check.id for check in discover_checks()}
