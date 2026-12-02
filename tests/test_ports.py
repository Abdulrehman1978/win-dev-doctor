"""Tests for listening TCP port detection."""

from __future__ import annotations

import socket

from win_dev_doctor.checks.ports import list_listening_ports


def test_list_listening_ports_detects_local_socket() -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    try:
        matches = list_listening_ports(port_filter=port)
        assert len(matches) >= 1
        assert any(m.port == port for m in matches)
    finally:
        srv.close()
