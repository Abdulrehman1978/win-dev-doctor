"""Tests for the PATH length diagnostic check."""

from __future__ import annotations

import pytest

from win_dev_doctor.checks.path_length import PathLengthCheck, get_path_length
from win_dev_doctor.models import Status


def test_get_path_length_explicit_and_env(monkeypatch: pytest.MonkeyPatch) -> None:
    assert get_path_length("abc;def") == 7

    monkeypatch.setenv("PATH", "C:\\Tools;D:\\Bin")
    assert get_path_length() == 15


def test_path_length_ok_at_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "a" * 1800)
    result = PathLengthCheck().run()

    assert result.check_id == "path-length"
    assert result.status == Status.OK
    assert "1800" in result.summary
    assert result.fix_hint is None


def test_path_length_warns_above_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "a" * 1801)
    result = PathLengthCheck().run()

    assert result.check_id == "path-length"
    assert result.status == Status.WARN
    assert "1801" in result.summary
    assert "1800" in result.summary
    assert result.fix_hint is not None


def test_path_length_empty_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PATH", raising=False)
    result = PathLengthCheck().run()

    assert result.status == Status.OK
    assert "0" in result.summary