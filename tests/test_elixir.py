"""Tests for the Elixir & Mix toolchain check."""

from __future__ import annotations

import subprocess

from win_dev_doctor.checks import elixir
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

ELIXIR_OUTPUT = (
    "Erlang/OTP 27 [erts-15.1.2] [source] [64-bit] [smp:8:8]\n\n"
    "Elixir 1.17.3 (compiled with Erlang/OTP 27)\n"
)
MIX_OUTPUT = (
    "Erlang/OTP 27 [erts-15.1.2] [source] [64-bit] [smp:8:8]\n\n"
    "Mix 1.17.3 (compiled with Erlang/OTP 27)\n"
)


def _which(*present: str):
    return lambda binary: f"/fake/{binary}" if binary in present else None


def test_absent_elixir_is_info(monkeypatch) -> None:
    monkeypatch.setattr(elixir.shutil, "which", _which())

    result = elixir.ElixirCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary
    assert "elixir-lang.org" in (result.fix_hint or "")


def test_installed_elixir_and_mix_is_ok(monkeypatch) -> None:
    monkeypatch.setattr(elixir.shutil, "which", _which("elixir", "mix"))
    outputs = {"/fake/elixir": ELIXIR_OUTPUT, "/fake/mix": MIX_OUTPUT}

    def fake_run(cmd, **kwargs):
        executable, flag = cmd
        assert flag == "--version"
        return subprocess.CompletedProcess(cmd, 0, stdout=outputs[executable], stderr="")

    monkeypatch.setattr(elixir.subprocess, "run", fake_run)

    result = elixir.ElixirCheck().run()

    assert result.status is Status.OK
    assert "Elixir 1.17.3 (compiled with Erlang/OTP 27)" in result.summary
    assert "Mix 1.17.3 (compiled with Erlang/OTP 27)" in result.summary
    assert "elixir: /fake/elixir" in result.details
    assert "mix: /fake/mix" in result.details


def test_missing_mix_warns(monkeypatch) -> None:
    monkeypatch.setattr(elixir.shutil, "which", _which("elixir"))

    result = elixir.ElixirCheck().run()

    assert result.status is Status.WARN
    assert "`mix`" in result.summary
    assert "incomplete Elixir toolchain" in result.summary


def test_missing_elixir_warns(monkeypatch) -> None:
    monkeypatch.setattr(elixir.shutil, "which", _which("mix"))

    result = elixir.ElixirCheck().run()

    assert result.status is Status.WARN
    assert "`elixir`" in result.summary
    assert "incomplete Elixir toolchain" in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(elixir.shutil, "which", _which("elixir", "mix"))

    def fake_run(cmd, **kwargs):
        if cmd[0] == "/fake/mix":
            raise subprocess.TimeoutExpired(cmd, 5)
        return subprocess.CompletedProcess(cmd, 0, stdout=ELIXIR_OUTPUT, stderr="")

    monkeypatch.setattr(elixir.subprocess, "run", fake_run)

    result = elixir.ElixirCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_check_is_discovered() -> None:
    assert "elixir" in {check.id for check in discover_checks()}
