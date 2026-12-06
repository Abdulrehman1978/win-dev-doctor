"""Tests for the bandwhich check."""

from __future__ import annotations

from win_dev_doctor.checks import bandwhich_tool
from win_dev_doctor.models import Status

VERSION = "bandwhich 0.23.1"


def test_missing_bandwhich_is_information(monkeypatch) -> None:
    monkeypatch.setattr(bandwhich_tool.shutil, "which", lambda binary: None)

    result = bandwhich_tool.BandwhichCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_bandwhich_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(bandwhich_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(bandwhich_tool, "_bandwhich_version", lambda: VERSION)

    result = bandwhich_tool.BandwhichCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(bandwhich_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(bandwhich_tool, "_bandwhich_version", lambda: None)

    result = bandwhich_tool.BandwhichCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(bandwhich_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert bandwhich_tool._bandwhich_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(bandwhich_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert bandwhich_tool._bandwhich_version() is None


def test_version_is_none_when_bandwhich_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(bandwhich_tool.subprocess, "run", fail)

    assert bandwhich_tool._bandwhich_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "bandwhich" in {check.id for check in discover_checks()}
