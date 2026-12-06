"""Tests for the make check."""

from __future__ import annotations

from win_dev_doctor.checks import make_tool
from win_dev_doctor.models import Status

VERSION = "GNU Make 4.4.1"


def test_missing_make_is_information(monkeypatch) -> None:
    monkeypatch.setattr(make_tool.shutil, "which", lambda binary: None)

    result = make_tool.MakeCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_make_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(make_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(make_tool, "_make_version", lambda: VERSION)

    result = make_tool.MakeCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(make_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(make_tool, "_make_version", lambda: None)

    result = make_tool.MakeCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(make_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert make_tool._make_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(make_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert make_tool._make_version() is None


def test_version_is_none_when_make_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(make_tool.subprocess, "run", fail)

    assert make_tool._make_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "make" in {check.id for check in discover_checks()}
