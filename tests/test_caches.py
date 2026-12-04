"""Tests for developer cache scanning and safe cleaning."""

from __future__ import annotations

import os
from pathlib import Path

from typer.testing import CliRunner

from win_dev_doctor.checks.caches import (
    CacheTarget,
    clean_cache_dir,
    directory_size,
    format_bytes,
    scan_caches,
)
from win_dev_doctor.cli import app


def test_format_bytes() -> None:
    assert format_bytes(512) == "512 B"
    assert format_bytes(1024) == "1.0 KB"
    assert format_bytes(1024 * 1024) == "1.0 MB"


def test_scan_and_clean_cache(tmp_path: Path) -> None:
    cache_dir = tmp_path / "fake_pip_cache"
    nested = cache_dir / "wheels"
    nested.mkdir(parents=True)
    (nested / "pkg.whl").write_bytes(b"x" * 4096)

    assert directory_size(cache_dir) == 4096

    targets = scan_caches([("pip", "pip cache", cache_dir)])
    assert len(targets) == 1
    assert targets[0].id == "pip"
    assert targets[0].size_bytes == 4096

    reclaimed, failed = clean_cache_dir(cache_dir)
    assert reclaimed == 4096
    assert failed == 0
    assert cache_dir.exists()
    assert directory_size(cache_dir) == 0


def test_scan_and_clean_cache_older_than(tmp_path: Path) -> None:
    now = 1_700_000_000.0
    old_ts = now - (45 * 86400)
    fresh_ts = now - (5 * 86400)

    cache_dir = tmp_path / "fake_uv_cache"
    old_dir = cache_dir / "old_pkg"
    fresh_dir = cache_dir / "fresh_pkg"
    old_empty_dir = cache_dir / "old_empty"
    fresh_empty_dir = cache_dir / "fresh_empty"
    for d in (old_dir, fresh_dir, old_empty_dir, fresh_empty_dir):
        d.mkdir(parents=True)

    old_file = old_dir / "archive.whl"
    old_file.write_bytes(b"a" * 2048)
    fresh_file = fresh_dir / "active.whl"
    fresh_file.write_bytes(b"b" * 1024)

    os.utime(old_file, (old_ts, old_ts))
    os.utime(old_dir, (old_ts, old_ts))
    os.utime(old_empty_dir, (old_ts, old_ts))
    os.utime(fresh_file, (fresh_ts, fresh_ts))
    os.utime(fresh_dir, (fresh_ts, fresh_ts))
    os.utime(fresh_empty_dir, (fresh_ts, fresh_ts))

    assert directory_size(cache_dir, older_than_days=30, _now=now) == 2048

    targets = scan_caches([("uv", "uv cache", cache_dir)], older_than_days=30, _now=now)
    assert len(targets) == 1
    assert targets[0].size_bytes == 2048

    reclaimed, failed = clean_cache_dir(cache_dir, older_than_days=30, _now=now)
    assert reclaimed == 2048
    assert failed == 0
    assert not old_file.exists()
    assert not old_dir.exists()
    assert not old_empty_dir.exists()
    assert fresh_file.exists()
    assert fresh_empty_dir.exists()
    assert directory_size(cache_dir) == 1024


def test_clean_cli_older_than(tmp_path: Path, monkeypatch) -> None:
    import time

    now = time.time()
    old_ts = now - (45 * 86400)
    fresh_ts = now - (5 * 86400)

    cache_dir = tmp_path / "fake_pip_cache"
    cache_dir.mkdir(parents=True)
    old_file = cache_dir / "stale.bin"
    fresh_file = cache_dir / "recent.bin"
    old_file.write_bytes(b"x" * 2048)
    fresh_file.write_bytes(b"y" * 1024)
    os.utime(old_file, (old_ts, old_ts))
    os.utime(fresh_file, (fresh_ts, fresh_ts))

    def fake_scan(older_than_days: int | None = None) -> list[CacheTarget]:
        return scan_caches([("pip", "pip cache", cache_dir)], older_than_days=older_than_days)

    monkeypatch.setattr("win_dev_doctor.cli.scan_caches", fake_scan)
    runner = CliRunner()

    dry = runner.invoke(app, ["clean", "--older-than", "30", "--dry-run"])
    assert dry.exit_code == 0
    assert "2.0 KB" in dry.stdout
    assert old_file.exists()

    res = runner.invoke(app, ["clean", "--older-than", "30", "--yes"])
    assert res.exit_code == 0
    assert "Reclaimed 2.0 KB" in res.stdout
    assert not old_file.exists()
    assert fresh_file.exists()

    invalid = runner.invoke(app, ["clean", "--older-than", "-1"])
    assert invalid.exit_code != 0
