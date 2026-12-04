"""Tests for the Git credential helper check."""

from __future__ import annotations

import pytest

from win_dev_doctor.checks.git_credentials import GitCredentialsCheck
from win_dev_doctor.models import Status

CHECK = "win_dev_doctor.checks.git_credentials"


@pytest.fixture
def git_present(monkeypatch):
    monkeypatch.setattr(f"{CHECK}.shutil.which", lambda binary: r"C:\Program Files\Git\cmd\git.exe")


def _helper(monkeypatch, value: str | None) -> None:
    monkeypatch.setattr(f"{CHECK}._git_config_get", lambda key: value if key == "credential.helper" else None)


def test_no_helper_warns_with_the_manager_hint(git_present, monkeypatch) -> None:
    _helper(monkeypatch, None)
    result = GitCredentialsCheck().run()
    assert result.status is Status.WARN
    assert result.summary == "No global git credential.helper is set"
    assert result.fix_hint == "git config --global credential.helper manager"


def test_an_empty_helper_counts_as_unset(git_present, monkeypatch) -> None:
    _helper(monkeypatch, "")
    assert GitCredentialsCheck().run().status is Status.WARN


def test_the_manager_helper_is_ok(git_present, monkeypatch) -> None:
    _helper(monkeypatch, "manager")
    result = GitCredentialsCheck().run()
    assert result.status is Status.OK
    assert result.summary == "credential.helper = manager"


def test_the_older_manager_core_name_is_ok_too(git_present, monkeypatch) -> None:
    _helper(monkeypatch, "manager-core")
    assert GitCredentialsCheck().run().status is Status.OK


def test_store_warns_about_plain_text(git_present, monkeypatch) -> None:
    _helper(monkeypatch, "store")
    result = GitCredentialsCheck().run()
    assert result.status is Status.WARN
    assert "plain text" in result.summary
    assert result.fix_hint == "git config --global credential.helper manager"


def test_a_helper_with_arguments_is_read_by_its_name(git_present, monkeypatch) -> None:
    _helper(monkeypatch, "manager --timeout 3600")
    assert GitCredentialsCheck().run().status is Status.OK


def test_an_unknown_helper_is_information(git_present, monkeypatch) -> None:
    _helper(monkeypatch, "cache --timeout=900")
    result = GitCredentialsCheck().run()
    assert result.status is Status.INFO
    assert result.summary == "credential.helper = cache --timeout=900"


def test_git_missing_is_information(monkeypatch) -> None:
    monkeypatch.setattr(f"{CHECK}.shutil.which", lambda binary: None)
    result = GitCredentialsCheck().run()
    assert result.status is Status.INFO
    assert result.summary == "git is not in PATH (skipped)"


def test_the_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "git-cred" in [check.id for check in discover_checks()]
