"""Tests for the redis-cli check."""

from __future__ import annotations

from win_dev_doctor.checks import redis_cli
from win_dev_doctor.models import Status

VERSION = "redis-cli 7.2.4"


def test_missing_redis_cli_is_information(monkeypatch) -> None:
    monkeypatch.setattr(redis_cli.shutil, "which", lambda binary: None)

    result = redis_cli.RedisCliCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_redis_cli_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(redis_cli.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(redis_cli, "_redis_cli_version", lambda: VERSION)

    result = redis_cli.RedisCliCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(redis_cli.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(redis_cli, "_redis_cli_version", lambda: None)

    result = redis_cli.RedisCliCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(redis_cli.subprocess, "run", lambda *args, **kwargs: Proc())

    assert redis_cli._redis_cli_version() == VERSION


def test_version_is_none_when_redis_cli_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(redis_cli.subprocess, "run", fail)

    assert redis_cli._redis_cli_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "redis-cli" in {check.id for check in discover_checks()}
