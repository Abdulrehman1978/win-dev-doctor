"""Tests for the CMake and Ninja check."""

import subprocess

import pytest

from win_dev_doctor.checks import cmake_ninja
from win_dev_doctor.models import Status


@pytest.mark.parametrize(
    ("installed", "status", "expected"),
    [
        ((), Status.INFO, "cmake: not on PATH; ninja: not on PATH"),
        (("cmake",), Status.OK, "cmake: cmake version 3.31.5; ninja: not on PATH"),
        (("ninja",), Status.OK, "cmake: not on PATH; ninja: 1.12.1"),
        (("cmake", "ninja"), Status.OK, "cmake: cmake version 3.31.5; ninja: 1.12.1"),
    ],
)
def test_reports_available_versions(monkeypatch, installed, status, expected):
    paths = {tool: f"/build tools/{tool}" for tool in installed}
    output = {"/build tools/cmake": "cmake version 3.31.5\n\nCMake suite", "/build tools/ninja": "1.12.1\n"}
    monkeypatch.setattr(cmake_ninja.shutil, "which", paths.get)

    def run(cmd, **kwargs):
        executable, flag = cmd
        assert executable in paths.values()
        assert flag == "--version"
        return subprocess.CompletedProcess(cmd, 0, stdout=output[executable], stderr="")

    monkeypatch.setattr(cmake_ninja.subprocess, "run", run)
    result = cmake_ninja.CMakeNinjaCheck().run()
    assert result.status is status
    assert result.summary == expected


def test_failed_cmake_still_reports_ninja(monkeypatch):
    monkeypatch.setattr(cmake_ninja.shutil, "which", lambda tool: tool)

    def run(cmd, **kwargs):
        if cmd[0] == "cmake":
            raise subprocess.TimeoutExpired(cmd, 3)
        return subprocess.CompletedProcess(cmd, 0, stdout="1.12.1\n", stderr="")

    monkeypatch.setattr(cmake_ninja.subprocess, "run", run)
    result = cmake_ninja.CMakeNinjaCheck().run()
    assert result.status is Status.WARN
    assert result.summary == "cmake: could not read version; ninja: 1.12.1"
