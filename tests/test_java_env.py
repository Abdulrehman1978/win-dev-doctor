"""Tests for the JAVA_HOME / java toolchain check."""

from __future__ import annotations

from pathlib import Path

from win_dev_doctor.checks import java_env
from win_dev_doctor.models import Status

JDK21 = 'openjdk version "21.0.5" 2024-10-15 LTS'
JDK8 = 'java version "1.8.0_431"'


def _make_jdk(root: Path, exe: str = "java.exe") -> Path:
    (root / "bin").mkdir(parents=True)
    java = root / "bin" / exe
    java.write_text("")
    return java


def _setup(monkeypatch, *, java_home: Path | None, path_java: Path | None, versions: dict) -> None:
    if java_home is None:
        monkeypatch.delenv("JAVA_HOME", raising=False)
    else:
        monkeypatch.setenv("JAVA_HOME", str(java_home))
    monkeypatch.setattr(java_env.shutil, "which", lambda binary: str(path_java) if path_java else None)
    monkeypatch.setattr(java_env, "_java_version", lambda executable: versions.get(str(executable)))


def test_absent_java_is_information(monkeypatch) -> None:
    _setup(monkeypatch, java_home=None, path_java=None, versions={})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_java_stub_without_runtime_is_information(tmp_path: Path, monkeypatch) -> None:
    stub = tmp_path / "usr" / "bin" / "java"
    _setup(monkeypatch, java_home=None, path_java=stub, versions={})

    assert java_env.JavaEnvCheck().run().status is Status.INFO


def test_valid_java_home_matching_path_is_ok(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk-21"
    java = _make_jdk(jdk)
    _setup(monkeypatch, java_home=jdk, path_java=java, versions={str(java): JDK21})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.OK
    assert "21.0.5" in result.summary
    assert f"JAVA_HOME={jdk}" in result.details


def test_unix_style_java_binary_is_accepted(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk-21"
    java = _make_jdk(jdk, exe="java")
    _setup(monkeypatch, java_home=jdk, path_java=java, versions={str(java): JDK21})

    assert java_env.JavaEnvCheck().run().status is Status.OK


def test_java_on_path_without_java_home_warns(tmp_path: Path, monkeypatch) -> None:
    java = _make_jdk(tmp_path / "jdk")
    _setup(monkeypatch, java_home=None, path_java=java, versions={str(java): JDK21})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.WARN
    assert "JAVA_HOME is not set" in result.summary
    assert JDK21 in result.details


def test_missing_java_home_folder_warns(tmp_path: Path, monkeypatch) -> None:
    _setup(monkeypatch, java_home=tmp_path / "removed-jdk", path_java=None, versions={})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.WARN
    assert "does not exist" in result.summary


def test_java_home_pointing_at_bin_folder_warns(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk"
    java = _make_jdk(jdk)
    _setup(monkeypatch, java_home=jdk / "bin", path_java=java, versions={str(java): JDK21})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.WARN
    assert "JDK root" in result.summary


def test_broken_java_home_binary_warns(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk"
    java = _make_jdk(jdk)
    _setup(monkeypatch, java_home=jdk, path_java=java, versions={})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.WARN
    assert "failed" in result.summary


def test_valid_java_home_not_on_path_warns(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk"
    java = _make_jdk(jdk)
    _setup(monkeypatch, java_home=jdk, path_java=None, versions={str(java): JDK21})

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.WARN
    assert "not on PATH" in result.summary
    assert str(jdk / "bin") in (result.fix_hint or "")


def test_path_java_shadowing_java_home_warns(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk-21"
    home_java = _make_jdk(jdk)
    javapath = _make_jdk(tmp_path / "Oracle" / "Java" / "javapath")
    _setup(
        monkeypatch,
        java_home=jdk,
        path_java=javapath,
        versions={str(home_java): JDK21, str(javapath): JDK8},
    )

    result = java_env.JavaEnvCheck().run()

    assert result.status is Status.WARN
    assert "different version" in result.summary
    assert f"PATH java version: {JDK8}" in result.details


def test_path_launcher_with_same_version_is_ok(tmp_path: Path, monkeypatch) -> None:
    jdk = tmp_path / "jdk-21"
    home_java = _make_jdk(jdk)
    launcher = _make_jdk(tmp_path / "launcher")
    _setup(
        monkeypatch,
        java_home=jdk,
        path_java=launcher,
        versions={str(home_java): JDK21, str(launcher): JDK21},
    )

    assert java_env.JavaEnvCheck().run().status is Status.OK


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "java" in {check.id for check in discover_checks()}
