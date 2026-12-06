"""Tests for the fd check."""

from __future__ import annotations

from win_dev_doctor.checks import fd_tool
from win_dev_doctor.models import Status

VERSION = "fd 10.2.0"


def test_missing_fd_is_information(monkeypatch) -> None:
    monkeypatch.setattr(fd_tool.shutil, "which", lambda binary: None)

    result = fd_tool.FdCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_fd_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(fd_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(fd_tool, "_fd_version", lambda: VERSION)

    result = fd_tool.FdCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(fd_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(fd_tool, "_fd_version", lambda: None)

    result = fd_tool.FdCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(fd_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert fd_tool._fd_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(fd_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert fd_tool._fd_version() is None


def test_version_is_none_when_fd_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(fd_tool.subprocess, "run", fail)

    assert fd_tool._fd_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "fd" in {check.id for check in discover_checks()}
