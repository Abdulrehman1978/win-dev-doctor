"""Free disk space diagnostics for shared and separate Windows drives."""

from pathlib import PureWindowsPath
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from win_dev_doctor.checks import disk_space
from win_dev_doctor.models import Status

GIB = 1024**3


@pytest.fixture
def usage(monkeypatch):
    monkeypatch.setattr(disk_space.sys, "platform", "win32")
    monkeypatch.setenv("SYSTEMDRIVE", "E:")
    monkeypatch.setattr(disk_space.os, "getcwd", lambda: r"D:\work")
    mock = Mock()
    monkeypatch.setattr(disk_space.shutil, "disk_usage", mock)
    return mock


def test_same_drive_at_threshold_is_checked_once(monkeypatch, usage):
    monkeypatch.setattr(disk_space.os, "getcwd", lambda: r"e:\work")
    usage.return_value = SimpleNamespace(free=10 * GIB)
    assert disk_space.DiskSpaceCheck().run().status is Status.OK
    usage.assert_called_once_with(PureWindowsPath("E:/"))


@pytest.mark.parametrize(("system", "workspace", "low_drive"), [(9, 20, "E:"), (20, 9, "D:")])
def test_warns_for_either_drive(usage, system, workspace, low_drive):
    usage.side_effect = [SimpleNamespace(free=system * GIB), SimpleNamespace(free=workspace * GIB)]
    result = disk_space.DiskSpaceCheck().run()
    assert usage.call_args_list == [call(PureWindowsPath("E:/")), call(PureWindowsPath("D:/"))]
    assert result.status is Status.WARN
    assert low_drive in result.summary


@pytest.mark.parametrize(("free", "expected"), [(20 * GIB, Status.INFO), (10 * GIB - 1, Status.WARN)])
def test_unreadable_drive_does_not_hide_other_result(usage, free, expected):
    usage.side_effect = [PermissionError("access denied"), SimpleNamespace(free=free)]
    result = disk_space.DiskSpaceCheck().run()
    assert result.status is expected
    assert "E:" in result.details[0] and "access denied" in result.details[0]
