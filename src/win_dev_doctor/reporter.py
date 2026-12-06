"""Render shareable Markdown and standalone HTML diagnostic reports."""

from __future__ import annotations

import getpass
import html
import json
import platform
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from win_dev_doctor import __version__
from win_dev_doctor.models import CheckResult, Status


def redact_text(text: str, username: str) -> str:
    """Mask the local OS username in Windows and POSIX paths."""
    if not username or len(username) < 2:
        return text
    return text.replace(f"\\{username}\\", "\\<USER>\\").replace(f"/{username}/", "/<USER>/")


def _clean(text: str, username: str, *, redact: bool) -> str:
    return redact_text(text, username) if redact else text


def render_markdown_report(results: list[CheckResult], *, redact: bool = True) -> str:
    """Format diagnostic results as a shareable Markdown document."""
    username = getpass.getuser()
    lines = [
        f"# win-dev-doctor Report (`v{__version__}`)",
        "",
        f"- **OS:** {platform.platform()}",
        f"- **Python:** {platform.python_version()}",
        "",
        "| Status | Check | Summary |",
        "|---|---|---|",
    ]
    for res in results:
        summary = _clean(res.summary, username, redact=redact)
        lines.append(f"| `{res.status.value.upper()}` | {res.name} | {summary} |")

    for res in results:
        if not res.details and not res.fix_hint:
            continue
        lines.extend(["", f"### {res.name} (`{res.check_id}`)"])
        for detail in res.details:
            lines.append(f"- {_clean(detail, username, redact=redact)}")
        if res.fix_hint:
            lines.append(f"- **Fix:** {_clean(res.fix_hint, username, redact=redact)}")

    return "\n".join(lines) + "\n"


_STATUS_COLORS: dict[Status, tuple[str, str]] = {
    Status.OK: ("#22c55e", "rgba(34, 197, 94, 0.14)"),
    Status.INFO: ("#38bdf8", "rgba(56, 189, 248, 0.14)"),
    Status.WARN: ("#eab308", "rgba(234, 179, 8, 0.14)"),
    Status.FAIL: ("#ef4444", "rgba(239, 68, 68, 0.14)"),
}


def render_html_report(results: list[CheckResult], *, redact: bool = True) -> str:
    """Format diagnostic results as a self-contained dark HTML dashboard."""
    username = getpass.getuser()
    counts = Counter(r.status for r in results)

    summary_cards = []
    for status in (Status.OK, Status.WARN, Status.FAIL, Status.INFO):
        fg, bg = _STATUS_COLORS[status]
        summary_cards.append(
            f'<div class="kpi" style="border-color:{fg}40;background:{bg}">'
            f'<span class="kpi-num" style="color:{fg}">{counts.get(status, 0)}</span>'
            f'<span class="kpi-label">{status.value.upper()}</span></div>'
        )

    rows = []
    for res in results:
        fg, bg = _STATUS_COLORS[res.status]
        badge = (
            f'<span class="pill" style="color:{fg};background:{bg};border-color:{fg}55">'
            f"{res.status.value.upper()}</span>"
        )
        summary_html = html.escape(_clean(res.summary, username, redact=redact))
        details_html = ""
        if res.details or res.fix_hint:
            items = "".join(
                f"<li>{html.escape(_clean(d, username, redact=redact))}</li>" for d in res.details
            )
            hint = ""
            if res.fix_hint:
                clean_hint = html.escape(_clean(res.fix_hint, username, redact=redact))
                hint = f'<div class="hint"><strong>Fix:</strong> <code>{clean_hint}</code></div>'
            details_html = f'<ul class="details">{items}</ul>{hint}'

        rows.append(
            "<tr>"
            f"<td>{badge}</td>"
            f'<td><div class="chk-name">{html.escape(res.name)}</div>'
            f'<div class="chk-meta">{html.escape(res.check_id)} · {html.escape(res.category)}</div></td>'
            f"<td><div>{summary_html}</div>{details_html}</td>"
            "</tr>"
        )

    os_info = html.escape(platform.platform())
    py_info = html.escape(platform.python_version())
    ver = html.escape(__version__)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>win-dev-doctor Report (v{ver})</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 32px 20px;
    background: #0b1017; color: #e6edf3;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    line-height: 1.5;
  }}
  .wrap {{ max-width: 980px; margin: 0 auto; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 16px;
    align-items: center; margin-bottom: 24px;
  }}
  h1 {{ margin: 0; font-size: 26px; font-weight: 700; }}
  h1 span {{ color: #38bdf8; }}
  .meta {{ color: #8b949e; font-size: 13px; margin-top: 4px; }}
  .kpis {{
    display: grid; grid-template-columns: repeat(4, minmax(110px, 1fr)); gap: 12px; margin-bottom: 24px;
  }}
  .kpi {{
    border: 1px solid #30363d; border-radius: 10px; padding: 12px 16px;
    display: flex; flex-direction: column;
  }}
  .kpi-num {{ font-size: 26px; font-weight: 700; line-height: 1.1; }}
  .kpi-label {{ font-size: 12px; color: #9fb0c3; margin-top: 4px; letter-spacing: 0.6px; }}
  .card {{ background: #111823; border: 1px solid #263140; border-radius: 12px; overflow: hidden; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ text-align: left; padding: 14px 16px; border-bottom: 1px solid #1e2836; vertical-align: top; }}
  th {{
    background: #151e2b; font-size: 12px; text-transform: uppercase;
    letter-spacing: 0.6px; color: #8b949e;
  }}
  tr:last-child td {{ border-bottom: none; }}
  .pill {{
    display: inline-block; padding: 3px 10px; border-radius: 999px; border: 1px solid;
    font-size: 11.5px; font-weight: 700; letter-spacing: 0.5px;
  }}
  .chk-name {{ font-weight: 600; color: #f0f6fc; }}
  .chk-meta {{ font-size: 12px; color: #7d8590; font-family: ui-monospace, Consolas, monospace; }}
  .details {{ margin: 8px 0 0; padding-left: 18px; color: #9fb0c3; font-size: 13px; }}
  .hint {{ margin-top: 8px; font-size: 12.5px; color: #cbd5e1; }}
  code {{
    background: #0b1017; border: 1px solid #263140; border-radius: 6px;
    padding: 2px 6px; font-family: ui-monospace, Consolas, monospace; font-size: 12px;
  }}
  @media (max-width: 680px) {{
    .kpis {{ grid-template-columns: repeat(2, 1fr); }}
  }}
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>win-dev-<span>doctor</span> report</h1>
        <div class="meta">v{ver} &middot; {os_info} &middot; Python {py_info}</div>
      </div>
    </header>
    <section class="kpis">{''.join(summary_cards)}</section>
    <div class="card">
      <table>
        <thead><tr><th>Status</th><th>Check</th><th>Details</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""


def export_diagnostic_bundle(
    output_zip: Path,
    results: list[CheckResult],
    path_data: dict[str, Any],
    *,
    redact: bool = True,
) -> Path:
    """Write a redacted diagnostic zip bundle containing HTML, Markdown, checks JSON, and PATH dump."""
    username = getpass.getuser()
    checks_json = _clean(json.dumps([r.to_dict() for r in results], indent=2), username, redact=redact)
    path_json = _clean(json.dumps(path_data, indent=2), username, redact=redact)
    md_text = render_markdown_report(results, redact=redact)
    html_text = render_html_report(results, redact=redact)

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.html", html_text)
        zf.writestr("report.md", md_text)
        zf.writestr("checks.json", checks_json)
        zf.writestr("path.json", path_json)
    return output_zip
