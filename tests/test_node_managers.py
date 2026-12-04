"""Tests for the Node.js version manager check."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.checks.node_managers import NodeManagersCheck, detect_managers
from win_dev_doctor.models import Status


def _manager(folder: Path, *names: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_text("", encoding="utf-8")
    return folder


def test_detect_managers_finds_each_one_once(tmp_path: Path) -> None:
    first = _manager(tmp_path / "first", "fnm.exe")
    second = _manager(tmp_path / "second", "fnm", "volta.exe")
    found = detect_managers(os.pathsep.join([str(first), str(second)]))
    assert found == [("fnm", str(first / "fnm.exe")), ("volta", str(second / "volta.exe"))]


def test_detect_managers_reads_the_nvm_cmd_shim(tmp_path: Path) -> None:
    folder = _manager(tmp_path / "nvm", "nvm.cmd")
    assert detect_managers(str(folder)) == [("nvm-windows", str(folder / "nvm.cmd"))]


def test_detect_managers_skips_directories_that_are_gone(tmp_path: Path) -> None:
    folder = _manager(tmp_path / "only", "volta.exe")
    path = os.pathsep.join([str(tmp_path / "missing"), "", str(folder)])
    assert detect_managers(path) == [("volta", str(folder / "volta.exe"))]


def test_no_manager_is_information_not_a_failure(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    result = NodeManagersCheck().run()
    assert result.status is Status.INFO
    assert result.summary == "No Node version manager on PATH"
    assert result.fix_hint


def test_one_manager_is_ok(tmp_path: Path, monkeypatch) -> None:
    folder = _manager(tmp_path / "fnm", "fnm.exe")
    monkeypatch.setenv("PATH", str(folder))
    result = NodeManagersCheck().run()
    assert result.status is Status.OK
    assert result.summary == "fnm on PATH"
    assert result.details == [f"fnm: {folder / 'fnm.exe'}"]


def test_two_managers_warn_and_name_both(tmp_path: Path, monkeypatch) -> None:
    fnm = _manager(tmp_path / "fnm", "fnm.exe")
    nvm = _manager(tmp_path / "nvm", "nvm.exe")
    monkeypatch.setenv("PATH", os.pathsep.join([str(nvm), str(fnm)]))
    result = NodeManagersCheck().run()
    assert result.status is Status.WARN
    assert result.summary == "2 Node version managers on PATH: nvm-windows, fnm"
    assert result.details == [f"nvm-windows: {nvm / 'nvm.exe'}", f"fnm: {fnm / 'fnm.exe'}"]
    assert "Keep one" in (result.fix_hint or "")


def test_the_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    ids = [check.id for check in discover_checks()]
    assert "node-managers" in ids
