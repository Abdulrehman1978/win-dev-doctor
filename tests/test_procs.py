"""Tests for the procs check."""

from __future__ import annotations

from win_dev_doctor.checks import procs_tool
from win_dev_doctor.models import Status

VERSION = "procs 0.14.8"


def test_missing_procs_is_information(monkeypatch) -> None:
    monkeypatch.setattr(procs_tool.shutil, "which", lambda binary: None)

    result = procs_tool.ProcsCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_procs_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(procs_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(procs_tool, "_procs_version", lambda: VERSION)

    result = procs_tool.ProcsCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(procs_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(procs_tool, "_procs_version", lambda: None)

    result = procs_tool.ProcsCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(procs_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert procs_tool._procs_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(procs_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert procs_tool._procs_version() is None


def test_version_is_none_when_procs_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(procs_tool.subprocess, "run", fail)

    assert procs_tool._procs_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "procs" in {check.id for check in discover_checks()}
