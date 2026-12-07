"""Tests for the Windows Python launcher check."""

from __future__ import annotations

import os
import subprocess

from win_dev_doctor.checks import python_launcher
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

LAUNCHER = r"C:\Windows\py.exe"
VERSION_OUTPUT = r" -V:3.13 * C:\Python313\python.exe" + "\n" + r" -V:3.12 C:\Python312\python.exe" + "\n"


def _which(monkeypatch, *, launcher=LAUNCHER, python=None) -> None:
    def which(binary: str) -> str | None:
        return {"py": launcher, "python": python}.get(binary)

    monkeypatch.setattr(python_launcher.shutil, "which", which)
    monkeypatch.setattr(python_launcher.sys, "platform", "win32")


def test_check_is_windows_only(monkeypatch) -> None:
    monkeypatch.setattr(python_launcher.sys, "platform", "darwin")

    result = python_launcher.PythonLauncherCheck().run()

    assert result.status is Status.INFO
    assert result.summary == "Skipped (Windows-only)"


def test_missing_launcher_does_not_start_a_process(monkeypatch) -> None:
    _which(monkeypatch, launcher=None)

    def unexpected_run(*args, **kwargs):
        raise AssertionError("Missing py launcher should not start a process")

    monkeypatch.setattr(python_launcher.subprocess, "run", unexpected_run)

    result = python_launcher.PythonLauncherCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_launcher_reports_registered_installations(monkeypatch) -> None:
    _which(monkeypatch)

    def run(args, **kwargs):
        assert args == [LAUNCHER, "-0p"]
        assert kwargs["timeout"] == 5
        return subprocess.CompletedProcess(args, 0, VERSION_OUTPUT, "")

    monkeypatch.setattr(python_launcher.subprocess, "run", run)

    result = python_launcher.PythonLauncherCheck().run()

    assert result.status is Status.OK
    assert result.summary == "Python launcher found (2 registered install(s))"
    assert result.details == [
        "-V:3.13 * C:\\Python313\\python.exe",
        "-V:3.12 C:\\Python312\\python.exe",
    ]


def test_unreadable_launcher_warns(monkeypatch) -> None:
    _which(monkeypatch)
    monkeypatch.setattr(
        python_launcher.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess([], 1, "", "failed"),
    )

    result = python_launcher.PythonLauncherCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_store_alias_warns_when_a_real_python_is_later_on_path(tmp_path, monkeypatch) -> None:
    store_dir = tmp_path / "WindowsApps"
    python_dir = tmp_path / "Python313"
    store_dir.mkdir()
    python_dir.mkdir()
    store_stub = store_dir / "python.exe"
    real_python = python_dir / "python.exe"
    store_stub.touch()
    real_python.touch()
    _which(monkeypatch, launcher=None, python=str(store_stub))
    monkeypatch.setenv("PATH", os.pathsep.join((str(store_dir), str(python_dir))))

    result = python_launcher.PythonLauncherCheck().run()

    assert result.status is Status.WARN
    assert "shadows" in result.summary
    assert str(real_python) in result.details[1]


def test_store_alias_without_later_python_does_not_warn(tmp_path, monkeypatch) -> None:
    store_dir = tmp_path / "WindowsApps"
    store_dir.mkdir()
    store_stub = store_dir / "python.exe"
    store_stub.touch()
    _which(monkeypatch, launcher=None, python=str(store_stub))
    monkeypatch.setenv("PATH", str(store_dir))

    result = python_launcher.PythonLauncherCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_check_is_discovered() -> None:
    assert "python-launcher" in {check.id for check in discover_checks()}
