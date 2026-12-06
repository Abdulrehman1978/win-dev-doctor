"""Tests for Hyper-V / WinNAT excluded TCP port range detection."""

from __future__ import annotations

import subprocess

from win_dev_doctor.checks import excluded_ports
from win_dev_doctor.checks.excluded_ports import (
    ExcludedPortRange,
    ExcludedPortsCheck,
    find_blocked_dev_ports,
    parse_excluded_port_ranges,
)
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

CLEAN_NETSH_OUTPUT = """
Protocol tcp Port Exclusion Ranges

Start Port    End Port
----------    --------
     49675       49774
     50000       50059     *
     51228       51327

* - Administered port exclusions.
"""

BLOCKED_LOCALIZED_OUTPUT = (
    "\r\n"
    "Plages d'exclusion de ports du protocole tcp\r\n"
    "\r\n"
    "Port de début    Port de fin\r\n"
    "-------------    -----------\r\n"
    "      2950\t\t   3049\r\n"
    "      5100       5200     *\r\n"
    "      8080       8080\r\n"
    "\r\n"
    "* - Exclusions de ports administrées.\r\n"
)


def test_parse_clean_netsh_output() -> None:
    ranges = parse_excluded_port_ranges(CLEAN_NETSH_OUTPUT)
    assert ranges == [
        ExcludedPortRange(49675, 49774, administered=False),
        ExcludedPortRange(50000, 50059, administered=True),
        ExcludedPortRange(51228, 51327, administered=False),
    ]


def test_parse_localized_and_whitespace_variations() -> None:
    ranges = parse_excluded_port_ranges(BLOCKED_LOCALIZED_OUTPUT)
    assert ranges == [
        ExcludedPortRange(2950, 3049, administered=False),
        ExcludedPortRange(5100, 5200, administered=True),
        ExcludedPortRange(8080, 8080, administered=False),
    ]


def test_parse_ignores_invalid_ranges() -> None:
    malformed = "9000 8000\n70000 70100\nnot a range\n3000 3010\n"
    assert parse_excluded_port_ranges(malformed) == [ExcludedPortRange(3000, 3010)]


def test_find_blocked_dev_ports_boundaries() -> None:
    ranges = [ExcludedPortRange(3000, 3001), ExcludedPortRange(8079, 8079)]
    blocked = find_blocked_dev_ports(ranges, frozenset({2999, 3000, 3001, 3002, 8080}))
    assert [(port, (r.start, r.end)) for port, r in blocked] == [
        (3000, (3000, 3001)),
        (3001, (3000, 3001)),
    ]


def test_check_ok_when_no_dev_ports_blocked(monkeypatch) -> None:
    monkeypatch.setattr(excluded_ports.sys, "platform", "win32")
    monkeypatch.setattr(excluded_ports, "_read_excluded_port_output", lambda: CLEAN_NETSH_OUTPUT)

    result = ExcludedPortsCheck().run()

    assert result.status is Status.OK
    assert result.check_id == "excluded-ports"
    assert result.category == "runtime"
    assert "3 excluded range(s)" in result.summary
    assert any("50000-50059 (administered)" in line for line in result.details)


def test_check_warns_when_dev_ports_blocked(monkeypatch) -> None:
    monkeypatch.setattr(excluded_ports.sys, "platform", "win32")
    monkeypatch.setattr(
        excluded_ports, "_read_excluded_port_output", lambda: BLOCKED_LOCALIZED_OUTPUT
    )

    result = ExcludedPortsCheck().run()

    assert result.status is Status.WARN
    assert "3000" in result.summary
    assert "5173" in result.summary
    assert "8080" in result.summary
    assert any(":3000 blocked by reserved range 2950-3049" in d for d in result.details)
    assert any(":5173 blocked by reserved range 5100-5200 (administered)" in d for d in result.details)
    assert any(":8080 blocked by reserved range 8080-8080" in d for d in result.details)
    assert result.fix_hint is not None
    assert "winnat" in result.fix_hint.lower()


def test_check_info_when_netsh_missing_or_fails(monkeypatch) -> None:
    monkeypatch.setattr(excluded_ports.sys, "platform", "win32")
    monkeypatch.setattr(excluded_ports.shutil, "which", lambda binary: None)

    result_missing = ExcludedPortsCheck().run()
    assert result_missing.status is Status.INFO
    assert "netsh unavailable" in result_missing.summary

    monkeypatch.setattr(excluded_ports.shutil, "which", lambda binary: "C:\\Windows\\System32\\netsh.exe")

    def raise_subproc(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="netsh", timeout=5)

    monkeypatch.setattr(excluded_ports.subprocess, "run", raise_subproc)
    result_timeout = ExcludedPortsCheck().run()
    assert result_timeout.status is Status.INFO


def test_check_non_windows_returns_info(monkeypatch) -> None:
    monkeypatch.setattr(excluded_ports.sys, "platform", "linux")
    result = ExcludedPortsCheck().run()
    assert result.status is Status.INFO
    assert result.summary == "Skipped (Windows-only)"


def test_check_is_discovered() -> None:
    checks = {c.id: c for c in discover_checks()}
    assert "excluded-ports" in checks
    assert checks["excluded-ports"].category == "runtime"
