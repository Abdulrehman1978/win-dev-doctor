"""Tests for the direnv availability check."""

from __future__ import annotations

from win_dev_doctor.checks import direnv_hook
from win_dev_doctor.models import Status

VERSION = "2.37.1"


def test_missing_direnv_is_information(monkeypatch) -> None:
    monkeypatch.setattr(direnv_hook.shutil, "which", lambda binary: None)

    result = direnv_hook.DirenvHookCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_direnv_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(direnv_hook.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(direnv_hook, "_direnv_version", lambda: VERSION)

    result = direnv_hook.DirenvHookCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(direnv_hook.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(direnv_hook, "_direnv_version", lambda: None)

    result = direnv_hook.DirenvHookCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\nextra output"
        stderr = ""

    monkeypatch.setattr(direnv_hook.subprocess, "run", lambda *args, **kwargs: Proc())

    assert direnv_hook._direnv_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(direnv_hook.subprocess, "run", lambda *args, **kwargs: Proc())

    assert direnv_hook._direnv_version() is None


def test_version_is_none_when_direnv_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(direnv_hook.subprocess, "run", fail)

    assert direnv_hook._direnv_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "direnv-hook" in {check.id for check in discover_checks()}
