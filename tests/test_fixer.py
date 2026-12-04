"""Tests for safe PATH/Git fixing, backup creation, and rollback."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor import fixer


def test_clean_path_entries_removes_missing_and_duplicates(tmp_path: Path) -> None:
    dir_a = tmp_path / "tools"
    dir_b = tmp_path / "bin"
    missing = tmp_path / "gone"
    dir_a.mkdir()
    dir_b.mkdir()

    raw = os.pathsep.join([str(dir_a), str(missing), str(dir_b), str(dir_a)])
    plan = fixer.clean_path_entries(raw)

    assert plan.has_changes is True
    assert plan.removed_missing == [str(missing)]
    assert plan.removed_duplicates == [str(dir_a)]
    assert plan.raw_after == os.pathsep.join([str(dir_a), str(dir_b)])


def test_apply_fixes_dry_run_does_not_write(monkeypatch, tmp_path: Path) -> None:
    dir_a = tmp_path / "ok"
    dir_a.mkdir()
    missing = tmp_path / "missing"

    monkeypatch.setattr(fixer, "read_user_path", lambda: (f"{dir_a}{os.pathsep}{missing}", 2))
    monkeypatch.setattr(
        fixer,
        "plan_git_fixes",
        lambda: fixer.GitFixPlan(changes={"core.longpaths": (None, "true")}),
    )

    written: list[str] = []
    monkeypatch.setattr(fixer, "write_user_path", lambda val, _t=None: written.append(val))

    summary = fixer.apply_fixes(dry_run=True, backup_dir=tmp_path / "backups")
    assert summary.applied is False
    assert summary.backup_file is None
    assert written == []


def test_apply_fixes_and_rollback(monkeypatch, tmp_path: Path) -> None:
    dir_a = tmp_path / "ok"
    dir_a.mkdir()
    missing = tmp_path / "missing"
    original_path = f"{dir_a}{os.pathsep}{missing}"

    state = {"path": original_path, "git": {"core.longpaths": None}}

    monkeypatch.setattr(fixer, "read_user_path", lambda: (state["path"], 2))
    monkeypatch.setattr(
        fixer,
        "write_user_path",
        lambda val, _t=None: state.__setitem__("path", val),
    )
    monkeypatch.setattr(
        fixer,
        "plan_git_fixes",
        lambda: fixer.GitFixPlan(changes={"core.longpaths": (None, "true")}),
    )
    monkeypatch.setattr(fixer.shutil, "which", lambda _name: "git")
    monkeypatch.setattr(
        fixer,
        "_git_set",
        lambda k, v: state["git"].__setitem__(k, v),
    )

    backup_dir = tmp_path / "backups"
    summary = fixer.apply_fixes(dry_run=False, backup_dir=backup_dir)

    assert summary.applied is True
    assert summary.backup_file is not None and summary.backup_file.exists()
    assert state["path"] == str(dir_a)
    assert state["git"]["core.longpaths"] == "true"

    restored = fixer.rollback_last_fix(backup_dir=backup_dir)
    assert restored == summary.backup_file
    assert state["path"] == original_path
    assert state["git"]["core.longpaths"] is None
