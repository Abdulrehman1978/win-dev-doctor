"""Tests for check auto-discovery registry."""

from win_dev_doctor.registry import discover_checks


def test_discover_all_checks() -> None:
    checks = discover_checks()
    ids = {c.id for c in checks}
    expected = {
        "path",
        "env",
        "long-paths",
        "symlinks",
        "tools",
        "git",
        "wsl",
        "ports",
        "caches",
        "defender",
    }
    assert expected.issubset(ids)


def test_discover_filtered_checks() -> None:
    checks = discover_checks(["path", "ports"])
    assert [c.id for c in checks] == ["path", "ports"]


def test_discover_unknown_check_returns_empty() -> None:
    assert discover_checks(["does-not-exist"]) == []
