"""Tests for PATH health diagnostics."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.checks.path_health import inspect_path


def test_inspect_path_detects_missing_duplicates_and_shadows(tmp_path: Path) -> None:
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    missing_dir = tmp_path / "does_not_exist"
    dir_a.mkdir()
    dir_b.mkdir()

    # Create shadowed python.exe in both dirs
    (dir_a / "python.exe").write_text("", encoding="utf-8")
    (dir_b / "python.exe").write_text("", encoding="utf-8")

    fake_path = os.pathsep.join([str(dir_a), str(dir_b), str(dir_a), str(missing_dir)])
    report = inspect_path(fake_path)

    assert len(report.entries) == 4
    assert report.missing == [str(missing_dir)]
    assert report.duplicates == [str(dir_a)]
    assert "python.exe" in report.shadows
    assert len(report.shadows["python.exe"]) == 2


def test_inspect_path_clean(tmp_path: Path) -> None:
    dir_a = tmp_path / "clean"
    dir_a.mkdir()
    report = inspect_path(str(dir_a))
    assert report.missing == []
    assert report.duplicates == []
    assert report.shadows == {}
