"""Tests for Go module cache discovery and size reporting."""

import subprocess

import pytest

from win_dev_doctor.checks import gomodcache
from win_dev_doctor.models import Status


def test_go_not_on_path(monkeypatch):
    monkeypatch.setattr(gomodcache.shutil, "which", lambda _: None)
    assert gomodcache.GoModCacheCheck().run().status is Status.INFO


@pytest.fixture
def cache(tmp_path, monkeypatch):
    path = tmp_path / "module cache"
    go = str(tmp_path / "go")
    monkeypatch.setattr(gomodcache.shutil, "which", lambda _: go)

    def go_env(cmd, **kwargs):
        assert cmd == [go, "env", "GOMODCACHE"]
        return subprocess.CompletedProcess(cmd, 0, f"{path}\n")

    monkeypatch.setattr(gomodcache.subprocess, "run", go_env)
    return path


def test_configured_cache_size(cache):
    module = cache / "example.com" / "m@v1"
    module.mkdir(parents=True)
    (module / "go.mod").write_bytes(b"x" * 512)
    (cache / "modules.txt").write_bytes(b"x" * 1536)
    result = gomodcache.GoModCacheCheck().run()
    assert result.status is Status.OK
    assert str(cache) in result.summary
    assert "2.0 KB" in result.summary


def test_unused_cache(cache):
    result = gomodcache.GoModCacheCheck().run()
    assert result.status is Status.INFO
    assert str(cache) in result.summary and "0 B" in result.summary
    assert not cache.exists()


def test_cache_is_a_file(cache):
    cache.touch()
    result = gomodcache.GoModCacheCheck().run()
    assert result.status is Status.WARN
    assert str(cache) in result.summary


def test_go_env_failure(monkeypatch):
    monkeypatch.setattr(gomodcache.shutil, "which", lambda _: "go")

    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, "go env")

    monkeypatch.setattr(gomodcache.subprocess, "run", fail)
    result = gomodcache.GoModCacheCheck().run()
    assert result.status is Status.WARN
    assert "GOMODCACHE" in result.summary
