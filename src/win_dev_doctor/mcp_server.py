"""Zero-dependency MCP (Model Context Protocol) stdio server for win-dev-doctor."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from win_dev_doctor import __version__
from win_dev_doctor.checks.caches import clean_cache_dir, format_bytes, scan_caches
from win_dev_doctor.checks.path_health import inspect_path
from win_dev_doctor.checks.ports import kill_port, list_listening_ports
from win_dev_doctor.registry import discover_checks

SUPPORTED_PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "run_health_check",
        "title": "Run Windows Developer Health Checks",
        "description": (
            "Run modular Windows developer environment diagnostics (PATH, env vars, "
            "LongPathsEnabled, symlinks, toolchain, git, WSL, ports, caches, Defender)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "only": {
                    "type": "string",
                    "description": "Optional comma-separated check IDs (e.g. 'path,env,long-paths,ports').",
                }
            },
        },
    },
    {
        "name": "inspect_path",
        "title": "Audit Windows PATH",
        "description": "Find missing directories, duplicate entries, and shadowed dev binaries in PATH.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_ports",
        "title": "List Listening TCP Ports",
        "description": "Inspect active listening TCP ports and owning processes (PID, name, exe).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "all_ports": {
                    "type": "boolean",
                    "description": "If true, list all listening TCP ports instead of only common dev ports.",
                },
                "port": {
                    "type": "integer",
                    "description": "Optional specific TCP port number to filter.",
                },
            },
        },
    },
    {
        "name": "kill_port",
        "title": "Kill Process on TCP Port",
        "description": "Terminate the process listening on a given local TCP port.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "port": {"type": "integer", "description": "TCP port number to free."},
                "force": {
                    "type": "boolean",
                    "description": "Force-kill immediately instead of graceful terminate.",
                },
            },
            "required": ["port"],
        },
    },
    {
        "name": "scan_caches",
        "title": "Scan Developer Package Caches",
        "description": "Measure reclaimable space in pip, uv, npm, pnpm, yarn, cargo, ruff, gradle, nuget.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "clean_caches",
        "title": "Clean Developer Package Caches",
        "description": "Safely clean specific developer caches (defaults to dry_run=true for safety).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "targets": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cache IDs to clean (e.g. ['pip', 'uv']). Empty cleans all found.",
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "Preview only without deleting files (default: true).",
                },
            },
        },
    },
]


def _text_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    text = payload if isinstance(payload, str) else json.dumps(payload, indent=2)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def call_mcp_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute a win-dev-doctor MCP tool and return an MCP CallToolResult dict."""
    args = arguments or {}

    if name == "run_health_check":
        only = args.get("only")
        selected = [s.strip() for s in str(only).split(",") if s.strip()] if only else None
        checks = discover_checks(selected)
        if not checks:
            return _text_result("No matching checks found.", is_error=True)
        return _text_result([c.run().to_dict() for c in checks])

    if name == "inspect_path":
        report = inspect_path()
        return _text_result(
            {
                "total_entries": len(report.entries),
                "missing": report.missing,
                "duplicates": report.duplicates,
                "shadows": report.shadows,
            }
        )

    if name == "list_ports":
        all_ports = bool(args.get("all_ports", False))
        port = args.get("port")
        port_int = int(port) if port is not None else None
        dev_only = not all_ports and port_int is None
        entries = list_listening_ports(dev_only=dev_only, port_filter=port_int)
        return _text_result(
            [
                {
                    "port": e.port,
                    "address": e.address,
                    "pid": e.pid,
                    "process": e.process_name,
                    "exe": e.exe,
                }
                for e in entries
            ]
        )

    if name == "kill_port":
        if "port" not in args:
            return _text_result("Missing required argument: port", is_error=True)
        port_int = int(args["port"])
        force = bool(args.get("force", False))
        killed, errors = kill_port(port_int, force=force)
        return _text_result(
            {
                "port": port_int,
                "killed": [{"pid": k.pid, "process": k.process_name} for k in killed],
                "errors": errors,
            },
            is_error=bool(errors and not killed),
        )

    if name == "scan_caches":
        caches = scan_caches()
        return _text_result(
            {
                "total_human": format_bytes(sum(c.size_bytes for c in caches)),
                "caches": [
                    {
                        "id": c.id,
                        "name": c.name,
                        "size_bytes": c.size_bytes,
                        "size_human": format_bytes(c.size_bytes),
                        "path": str(c.path),
                    }
                    for c in caches
                ],
            }
        )

    if name == "clean_caches":
        dry_run = bool(args.get("dry_run", True))
        raw_targets = args.get("targets") or []
        wanted = {str(t).strip().lower() for t in raw_targets if str(t).strip()}
        caches = scan_caches()
        if wanted:
            caches = [c for c in caches if c.id.lower() in wanted]

        if dry_run:
            return _text_result(
                {
                    "dry_run": True,
                    "reclaimable_human": format_bytes(sum(c.size_bytes for c in caches)),
                    "targets": [c.id for c in caches],
                }
            )

        cleaned = []
        for c in caches:
            reclaimed, failed = clean_cache_dir(c.path)
            cleaned.append(
                {
                    "id": c.id,
                    "reclaimed_human": format_bytes(reclaimed),
                    "failed_items": failed,
                }
            )
        return _text_result({"dry_run": False, "cleaned": cleaned})

    return _text_result(f"Unknown tool: {name}", is_error=True)


def handle_jsonrpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 MCP message. Returns response dict or None for notifications."""
    msg_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}

    if msg_id is None:
        return None

    if method == "initialize":
        requested = str(params.get("protocolVersion", ""))
        version = requested if requested in SUPPORTED_PROTOCOL_VERSIONS else SUPPORTED_PROTOCOL_VERSIONS[0]
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": "win-dev-doctor",
                    "title": "Win Dev Doctor MCP",
                    "version": __version__,
                },
                "instructions": (
                    "Diagnose Windows developer environments: check PATH, env vars, "
                    "LongPathsEnabled, symlinks, ports, and package caches."
                ),
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = params.get("arguments") or {}
        try:
            result = call_mcp_tool(tool_name, tool_args)
            return {"jsonrpc": "2.0", "id": msg_id, "result": result}
        except Exception as exc:  # pragma: no cover
            return {"jsonrpc": "2.0", "id": msg_id, "result": _text_result(str(exc), is_error=True)}

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    """Run the MCP JSON-RPC 2.0 stdio loop."""
    in_stream = sys.stdin if stdin is None else stdin
    out_stream = sys.stdout if stdout is None else stdout

    for raw_line in in_stream:
        line = raw_line.strip().lstrip("\ufeff")
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            out_stream.write(json.dumps(err) + "\n")
            out_stream.flush()
            continue

        if not isinstance(msg, dict):
            continue
        response = handle_jsonrpc_message(msg)
        if response is not None:
            out_stream.write(json.dumps(response) + "\n")
            out_stream.flush()
