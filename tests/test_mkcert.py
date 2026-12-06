"""Tests for the mkcert availability check."""

from __future__ import annotations

from win_dev_doctor.checks import mkcert
from win_dev_doctor.models import Status

VERSION = "v1.4.4"


def test_missing_mkcert_is_information(monkeypatch) -> None:
    monkeypatch.setattr(mkcert.shutil, "which", lambda binary: None)

    result = mkcert.MkcertCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_mkcert_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(mkcert.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(mkcert, "_mkcert_version", lambda: VERSION)

    result = mkcert.MkcertCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(mkcert.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(mkcert, "_mkcert_version", lambda: None)

    result = mkcert.MkcertCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(mkcert.subprocess, "run", lambda *args, **kwargs: Proc())

    assert mkcert._mkcert_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(mkcert.subprocess, "run", lambda *args, **kwargs: Proc())

    assert mkcert._mkcert_version() is None


def test_version_is_none_when_mkcert_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(mkcert.subprocess, "run", fail)

    assert mkcert._mkcert_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "mkcert" in {check.id for check in discover_checks()}
