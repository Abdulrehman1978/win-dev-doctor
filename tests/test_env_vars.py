"""Tests for developer environment variable diagnostics."""

from __future__ import annotations

from pathlib import Path

from win_dev_doctor.checks.env_vars import inspect_dev_env


def test_inspect_dev_env_clean(tmp_path: Path) -> None:
    env = {"TEMP": str(tmp_path), "TMP": str(tmp_path)}
    warnings, notes = inspect_dev_env(env)
    assert warnings == []
    assert notes == []


def test_inspect_dev_env_detects_missing_temp_and_pythonpath(tmp_path: Path) -> None:
    missing = tmp_path / "no_such_dir"
    env = {
        "TEMP": str(missing),
        "TMP": str(tmp_path),
        "PYTHONPATH": r"C:\old_python\lib",
        "HTTPS_PROXY": "http://127.0.0.1:8080",
    }
    warnings, notes = inspect_dev_env(env)
    assert any("TEMP points to missing directory" in w for w in warnings)
    assert any("PYTHONPATH is set globally" in w for w in warnings)
    assert notes == ["Proxy env vars active: HTTPS_PROXY"]
