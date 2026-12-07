"""Tests for the global Git branch and pull defaults check."""

import shutil

import pytest

from win_dev_doctor.checks import git_defaults
from win_dev_doctor.models import Status


@pytest.mark.skipif(shutil.which("git") is None, reason="requires Git")
@pytest.mark.parametrize(
    ("config", "status", "branch", "rebase"),
    [
        ("[init]\n defaultBranch = trunk\n[pull]\n rebase = merges\n", Status.OK, "trunk", "merges"),
        ("[pull]\n rebase = false\n", Status.INFO, "(not set or unavailable)", "false"),
        ("", Status.INFO, "(not set or unavailable)", "(not set or unavailable)"),
    ],
)
def test_reports_global_settings(monkeypatch, tmp_path, config, status, branch, rebase):
    config_file = tmp_path / "gitconfig"
    config_file.write_text(config, encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config_file))

    result = git_defaults.GitDefaultsCheck().run()

    assert result.status is status
    assert f"init.defaultBranch={branch}" in result.summary
    assert f"pull.rebase={rebase}" in result.summary


def test_no_git_is_informational(monkeypatch):
    monkeypatch.setattr(git_defaults.shutil, "which", lambda _: None)
    result = git_defaults.GitDefaultsCheck().run()
    assert result.status is Status.INFO
    assert "PATH" in result.summary
