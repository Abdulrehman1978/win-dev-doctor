"""Tests for the shfmt check."""

from __future__ import annotations

from win_dev_doctor.checks import shfmt
from win_dev_doctor.models import Status

VERSION = "v3.10.0"


def test_missing_shfmt_is_information(monkeypatch) -> None:
    monkeypatch.setattr(shfmt.shutil, "which", lambda binary: None)

    result = shfmt.ShfmtCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_shfmt_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(shfmt.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(shfmt, "_shfmt_version", lambda: VERSION)

    result = shfmt.ShfmtCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(shfmt.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(shfmt, "_shfmt_version", lambda: None)

    result = shfmt.ShfmtCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(shfmt.subprocess, "run", lambda *args, **kwargs: Proc())

    assert shfmt._shfmt_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(shfmt.subprocess, "run", lambda *args, **kwargs: Proc())

    assert shfmt._shfmt_version() is None


def test_version_is_none_when_shfmt_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(shfmt.subprocess, "run", fail)

    assert shfmt._shfmt_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "shfmt" in {check.id for check in discover_checks()}
