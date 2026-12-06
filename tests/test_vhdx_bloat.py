from win_dev_doctor.checks.vhdx_bloat import VhdxBloatCheck, find_vhdx_files
from win_dev_doctor.models import Status


def test_find_vhdx_files_discovers_docker_and_wsl_disks(tmp_path) -> None:
    docker_disk = tmp_path / "Docker" / "wsl" / "disk" / "docker_data.vhdx"
    wsl_disk = tmp_path / "Packages" / "CanonicalGroupLimited.Ubuntu_1" / "LocalState" / "ext4.vhdx"
    docker_disk.parent.mkdir(parents=True)
    wsl_disk.parent.mkdir(parents=True)
    docker_disk.write_bytes(b"a" * 128)
    wsl_disk.write_bytes(b"b" * 256)

    disks = find_vhdx_files(tmp_path)
    assert len(disks) == 2
    assert sum(sz for _, sz in disks) == 384


def test_vhdx_check_warns_when_oversized(tmp_path) -> None:
    docker_disk = tmp_path / "Docker" / "wsl" / "data" / "ext4.vhdx"
    docker_disk.parent.mkdir(parents=True)
    docker_disk.write_bytes(b"x" * 2048)

    res = VhdxBloatCheck(local_app_data=tmp_path, warn_threshold_bytes=1024).run()
    assert res.status == Status.WARN
    assert "oversized VHDX" in res.summary
    assert "Optimize-VHD" in (res.fix_hint or "")


def test_vhdx_check_ok_and_info_states(tmp_path) -> None:
    empty_res = VhdxBloatCheck(local_app_data=tmp_path, warn_threshold_bytes=1024).run()
    assert empty_res.status == Status.INFO

    docker_disk = tmp_path / "Docker" / "wsl" / "data" / "ext4.vhdx"
    docker_disk.parent.mkdir(parents=True)
    docker_disk.write_bytes(b"x" * 512)
    ok_res = VhdxBloatCheck(local_app_data=tmp_path, warn_threshold_bytes=1024).run()
    assert ok_res.status == Status.OK
