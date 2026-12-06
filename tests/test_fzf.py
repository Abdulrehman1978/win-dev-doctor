"""Tests for the fzf check."""

from __future__ import annotations

from win_dev_doctor.checks import fzf_tool
from win_dev_doctor.models import Status

VERSION = "0.56.3 (b6c04e3)"


def test_missing_fzf_is_information(monkeypatch) -> None:
    monkeypatch.setattr(fzf_tool.shutil, "which", lambda binary: None)

    result = fzf_tool.FzfCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_fzf_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(fzf_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(fzf_tool, "_fzf_version", lambda: VERSION)

    result = fzf_tool.FzfCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(fzf_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(fzf_tool, "_fzf_version", lambda: None)

    result = fzf_tool.FzfCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(fzf_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert fzf_tool._fzf_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(fzf_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert fzf_tool._fzf_version() is None


def test_version_is_none_when_fzf_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(fzf_tool.subprocess, "run", fail)

    assert fzf_tool._fzf_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "fzf" in {check.id for check in discover_checks()}
