"""Tests for the ripgrep check."""

from __future__ import annotations

from win_dev_doctor.checks import ripgrep
from win_dev_doctor.models import Status

VERSION = "ripgrep 14.1.1 (rev 4649aa9700)"


def test_missing_rg_is_information(monkeypatch) -> None:
    monkeypatch.setattr(ripgrep.shutil, "which", lambda binary: None)

    result = ripgrep.RipgrepCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_rg_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(ripgrep.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(ripgrep, "_rg_version", lambda: VERSION)

    result = ripgrep.RipgrepCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(ripgrep.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(ripgrep, "_rg_version", lambda: None)

    result = ripgrep.RipgrepCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(ripgrep.subprocess, "run", lambda *args, **kwargs: Proc())

    assert ripgrep._rg_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(ripgrep.subprocess, "run", lambda *args, **kwargs: Proc())

    assert ripgrep._rg_version() is None


def test_version_is_none_when_rg_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(ripgrep.subprocess, "run", fail)

    assert ripgrep._rg_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "ripgrep" in {check.id for check in discover_checks()}
