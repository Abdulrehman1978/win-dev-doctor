"""Tests for the jq check."""

from __future__ import annotations

from win_dev_doctor.checks import jq_tool
from win_dev_doctor.models import Status

VERSION = "jq-1.7.1"


def test_missing_jq_is_information(monkeypatch) -> None:
    monkeypatch.setattr(jq_tool.shutil, "which", lambda binary: None)

    result = jq_tool.JqCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_jq_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(jq_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(jq_tool, "_jq_version", lambda: VERSION)

    result = jq_tool.JqCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(jq_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(jq_tool, "_jq_version", lambda: None)

    result = jq_tool.JqCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(jq_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert jq_tool._jq_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(jq_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert jq_tool._jq_version() is None


def test_version_is_none_when_jq_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(jq_tool.subprocess, "run", fail)

    assert jq_tool._jq_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "jq" in {check.id for check in discover_checks()}
