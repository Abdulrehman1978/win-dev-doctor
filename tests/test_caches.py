"""Tests for developer cache scanning and safe cleaning."""

from __future__ import annotations

from pathlib import Path

from win_dev_doctor.checks.caches import clean_cache_dir, directory_size, format_bytes, scan_caches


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
