"""Tests for the act check."""

from __future__ import annotations

from win_dev_doctor.checks import act_tool
from win_dev_doctor.models import Status

VERSION = "act version 0.2.74"


def test_missing_act_is_information(monkeypatch) -> None:
    monkeypatch.setattr(act_tool.shutil, "which", lambda binary: None)

    result = act_tool.ActCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_act_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(act_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(act_tool, "_act_version", lambda: VERSION)

    result = act_tool.ActCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(act_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(act_tool, "_act_version", lambda: None)

    result = act_tool.ActCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(act_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert act_tool._act_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(act_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert act_tool._act_version() is None


def test_version_is_none_when_act_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(act_tool.subprocess, "run", fail)

    assert act_tool._act_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "act" in {check.id for check in discover_checks()}
