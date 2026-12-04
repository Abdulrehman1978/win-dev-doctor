"""Tests for CLI commands using Typer CliRunner."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from win_dev_doctor.cli import app

runner = CliRunner()


def test_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "win-dev-doctor" in result.stdout


def test_list_command() -> None:
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "path" in result.stdout
    assert "ports" in result.stdout
    assert "caches" in result.stdout


def test_check_json_subset() -> None:
    result = runner.invoke(app, ["check", "--only", "path,long-paths", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert [item["id"] for item in data] == ["path", "long-paths"]


def test_path_json() -> None:
    result = runner.invoke(app, ["path", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "total_entries" in data
    assert "missing" in data
    assert "duplicates" in data


def test_ports_json() -> None:
    result = runner.invoke(app, ["ports", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)


def test_report_markdown(tmp_path) -> None:
    out_file = tmp_path / "doctor.md"
    result = runner.invoke(app, ["report", "--output", str(out_file)])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "# win-dev-doctor Report" in content
    assert "| Status | Check | Summary |" in content


def test_report_html_autodetect(tmp_path) -> None:
    out_file = tmp_path / "doctor.html"
    result = runner.invoke(app, ["report", "--output", str(out_file)])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "win-dev-<span>doctor</span> report" in content


def test_setup_dry_run_explicit_client(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["setup", "--client", "claude-code", "--dry-run"])
    assert result.exit_code == 0
    assert "added" in result.stdout
    assert not (tmp_path / ".mcp.json").exists()
