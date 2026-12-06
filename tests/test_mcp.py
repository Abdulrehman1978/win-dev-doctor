"""Tests for the zero-dependency MCP stdio server."""

from __future__ import annotations

import io
import json

from win_dev_doctor.mcp_server import handle_jsonrpc_message, serve_stdio


def test_mcp_initialize_and_tools_list() -> None:
    init_resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-11-25", "capabilities": {}},
        }
    )
    assert init_resp is not None
    assert init_resp["result"]["protocolVersion"] == "2025-11-25"
    assert init_resp["result"]["serverInfo"]["name"] == "win-dev-doctor"

    # Notification must return None
    assert handle_jsonrpc_message({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    list_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert list_resp is not None
    tool_names = {t["name"] for t in list_resp["result"]["tools"]}
    assert {
        "run_health_check",
        "inspect_path",
        "list_ports",
        "kill_port",
        "scan_caches",
        "clean_caches",
    }.issubset(tool_names)


def test_mcp_tools_call_run_health_check_and_inspect_path() -> None:
    resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "run_health_check", "arguments": {"only": "path,env"}},
        }
    )
    assert resp is not None
    assert resp["result"]["isError"] is False
    payload = json.loads(resp["result"]["content"][0]["text"])
    assert [item["id"] for item in payload] == ["path", "env"]

    path_resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "inspect_path", "arguments": {}},
        }
    )
    assert path_resp is not None
    path_data = json.loads(path_resp["result"]["content"][0]["text"])
    assert "total_entries" in path_data


def test_mcp_stdio_loop() -> None:
    stdin = io.StringIO(
        "\ufeff"
        + json.dumps({"jsonrpc": "2.0", "id": 10, "method": "ping"})
        + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 11, "method": "unknown/method"})
        + "\n"
    )
    stdout = io.StringIO()
    serve_stdio(stdin=stdin, stdout=stdout)

    lines = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert len(lines) == 2
    assert lines[0] == {"jsonrpc": "2.0", "id": 10, "result": {}}
    assert lines[1]["error"]["code"] == -32601


def test_mcp_preview_fixes_and_generate_report(tmp_path) -> None:
    preview_resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 20,
            "method": "tools/call",
            "params": {"name": "preview_fixes", "arguments": {}},
        }
    )
    assert preview_resp is not None
    preview_data = json.loads(preview_resp["result"]["content"][0]["text"])
    assert preview_data["dry_run"] is True
    assert "path_plan" in preview_data
    assert "git_plan" in preview_data

    out_html = tmp_path / "mcp-report.html"
    report_resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 21,
            "method": "tools/call",
            "params": {
                "name": "generate_report",
                "arguments": {"format": "html", "only": "path,git", "output_path": str(out_html)},
            },
        }
    )
    assert report_resp is not None
    report_data = json.loads(report_resp["result"]["content"][0]["text"])
    assert report_data["format"] == "html"
    assert "<!DOCTYPE html>" in out_html.read_text(encoding="utf-8")
