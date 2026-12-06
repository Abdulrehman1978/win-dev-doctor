"""Tests for the yq check."""

from __future__ import annotations

from win_dev_doctor.checks import yq
from win_dev_doctor.models import Status

VERSION = "yq (https://github.com/mikefarah/yq/) version v4.44.3"


def test_missing_yq_is_information(monkeypatch) -> None:
    monkeypatch.setattr(yq.shutil, "which", lambda binary: None)

    result = yq.YqCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_yq_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(yq.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(yq, "_yq_version", lambda: VERSION)

    result = yq.YqCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(yq.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(yq, "_yq_version", lambda: None)

    result = yq.YqCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(yq.subprocess, "run", lambda *args, **kwargs: Proc())

    assert yq._yq_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(yq.subprocess, "run", lambda *args, **kwargs: Proc())

    assert yq._yq_version() is None


def test_version_is_none_when_yq_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(yq.subprocess, "run", fail)

    assert yq._yq_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "yq" in {check.id for check in discover_checks()}
