"""Tests for the sqlite3 CLI check."""

from __future__ import annotations

from win_dev_doctor.checks import sqlite_cli
from win_dev_doctor.models import Status

VERSION = "3.45.1 2024-01-30 16:01:20 e876e51a0ed5c5b3126f52e532044363a014 (64-bit)"


def test_missing_sqlite3_is_information(monkeypatch) -> None:
    monkeypatch.setattr(sqlite_cli.shutil, "which", lambda binary: None)

    result = sqlite_cli.SqliteCliCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_sqlite3_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(sqlite_cli.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(sqlite_cli, "_sqlite_version", lambda: VERSION)

    result = sqlite_cli.SqliteCliCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(sqlite_cli.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(sqlite_cli, "_sqlite_version", lambda: None)

    result = sqlite_cli.SqliteCliCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "sqlite3" in {check.id for check in discover_checks()}
