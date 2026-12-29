"""Web demo UI: a snow-globe dashboard for the daily shortlist.

Standard library only (http.server), so it runs anywhere a Sprite does.
Endpoints:
  GET  /            dashboard HTML
  GET  /api/scan    JSON verdicts
  POST /api/scan    re-run the scan, JSON verdicts
  GET  /api/report  Markdown report
"""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .data import load_opportunities
from .engine import Verdict, screen
from .report import RULES, render_report


def run_scan() -> tuple[list[Verdict], str]:
    opportunities, source_label = load_opportunities()
    return screen(opportunities), source_label


def _card(verdict: Verdict) -> str:
    opp = verdict.opportunity
    demo = '<span class="badge demo">DEMO FIXTURE</span>' if opp.demo_fixture else ""
    status = "qualified" if verdict.qualified else "rejected"
    prize = opp.prize_pool_usd or opp.prize_usd
    detail_items = verdict.highlights if verdict.qualified else verdict.reasons
    details = "".join(f"<li>{html.escape(item)}</li>" for item in detail_items)
    link = (
        f'<a href="{html.escape(opp.url)}" target="_blank" rel="noreferrer">'
        f"{html.escape(opp.platform)}</a>"
        if opp.url
        else html.escape(opp.platform)
    )
    return f"""
    <article class="card {status}">
      <header>
        <h3>{html.escape(opp.title)} {demo}</h3>
        <span class="score">{verdict.score}<small>/100</small></span>
      </header>
      <p class="meta">{link} &middot; ${prize:,.0f} &middot;
        {opp.submissions} submissions &middot; {opp.winners} winner(s)</p>
      <ul>{details}</ul>
    </article>"""


def render_dashboard(verdicts: list[Verdict], source_label: str) -> str:
    qualified = [v for v in verdicts if v.qualified]
    rejected = [v for v in verdicts if not v.qualified]
    rules = "".join(f"<li>{html.escape(rule)}</li>" for rule in RULES)
    qualified_cards = "".join(_card(v) for v in qualified) or (
        '<p class="empty">No qualified opportunities today. '
        "That is the filter working, not failing.</p>"
    )
    rejected_cards = "".join(_card(v) for v in rejected)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bounty Scout - daily shortlist</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: ui-rounded, "Segoe UI", system-ui, sans-serif;
    background: radial-gradient(1200px 700px at 50% -10%, #274b73 0%, #12263f 45%, #0a1626 100%);
    color: #eef4fb; min-height: 100vh; overflow-x: hidden;
  }}
  .snow {{ position: fixed; inset: 0; pointer-events: none; opacity: .55;
    background-image:
      radial-gradient(2px 2px at 20px 30px, #fff 50%, transparent 51%),
      radial-gradient(1.5px 1.5px at 130px 90px, #fff 50%, transparent 51%),
      radial-gradient(2.5px 2.5px at 70px 160px, #fff 50%, transparent 51%),
      radial-gradient(1.5px 1.5px at 190px 40px, #fff 50%, transparent 51%);
    background-size: 240px 240px; animation: fall 14s linear infinite; }}
  @keyframes fall {{ from {{ background-position: 0 -240px; }} to {{ background-position: 60px 240px; }} }}
  main {{ max-width: 980px; margin: 0 auto; padding: 40px 20px 64px; position: relative; }}
  .globe {{ text-align: center; margin-bottom: 8px; font-size: 54px; }}
  h1 {{ text-align: center; margin: 0; font-size: 42px; letter-spacing: .5px; }}
  .tagline {{ text-align: center; color: #b9cfe6; margin: 10px auto 6px; max-width: 640px; }}
  .source {{ text-align: center; color: #7fa3c4; font-size: 13px; }}
  .toolbar {{ text-align: center; margin: 22px 0 6px; }}
  button {{
    background: linear-gradient(180deg, #e2543e, #c23a28); color: #fff; border: 0;
    padding: 12px 26px; border-radius: 999px; font-size: 16px; cursor: pointer;
    box-shadow: 0 6px 18px rgba(0,0,0,.35); }}
  button:hover {{ filter: brightness(1.08); }}
  h2 {{ margin: 36px 0 14px; font-size: 22px; }}
  h2 .count {{ color: #8fd0a8; }}
  h2 .count.bad {{ color: #f0a08f; }}
  .card {{
    background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.14);
    border-radius: 16px; padding: 16px 20px; margin-bottom: 14px;
    backdrop-filter: blur(4px); }}
  .card.qualified {{ border-left: 5px solid #57c785; }}
  .card.rejected {{ border-left: 5px solid #c2543e; opacity: .92; }}
  .card header {{ display: flex; justify-content: space-between; gap: 16px; align-items: start; }}
  .card h3 {{ margin: 0; font-size: 17px; }}
  .score {{ font-size: 24px; font-weight: 700; color: #ffd98a; white-space: nowrap; }}
  .score small {{ font-size: 12px; color: #b9cfe6; }}
  .meta {{ color: #a9c2dc; font-size: 13px; margin: 6px 0; }}
  .meta a {{ color: #9fd0ff; }}
  .card ul {{ margin: 8px 0 2px; padding-left: 20px; color: #d7e5f4; font-size: 14px; }}
  .badge.demo {{ background: #ffd98a; color: #5a3d00; font-size: 11px; font-weight: 700;
    padding: 2px 8px; border-radius: 999px; vertical-align: middle; }}
  .panel {{ background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.12);
    border-radius: 16px; padding: 18px 24px; }}
  .panel ul {{ margin: 6px 0; padding-left: 20px; color: #d7e5f4; font-size: 14px; }}
  .empty {{ color: #b9cfe6; }}
  footer {{ text-align: center; color: #7fa3c4; font-size: 13px; margin-top: 40px; }}
</style>
</head>
<body>
<div class="snow"></div>
<main>
  <div class="globe" aria-hidden="true">&#127877;</div>
  <h1>Bounty Scout</h1>
  <p class="tagline">A personal agent living on a Fly.io Sprite. Every day it
  screens AI bounty opportunities and only bothers its owner when one is
  actually worth doing: free to enter, AI allowed, prize escrowed, and the
  maths makes sense.</p>
  <p class="source">Source: {html.escape(source_label)}</p>
  <div class="toolbar">
    <button id="rescan" type="button">Re-run scan</button>
  </div>

  <h2>Qualified <span class="count">({len(qualified)})</span></h2>
  {qualified_cards}

  <h2>Rejected, with reasons <span class="count bad">({len(rejected)})</span></h2>
  {rejected_cards}

  <h2>Screening rules</h2>
  <section class="panel"><ul>{rules}</ul></section>

  <h2>Safety boundary</h2>
  <section class="panel">
    <p>Bounty Scout only screens and reports. It never registers accounts,
    submits work, connects a wallet, or touches seed phrases. Registration,
    final submission, KYC and receiving payment are always done by the
    owner personally. GitHub access goes through a Sprites connector, so
    the credential never enters the Sprite.</p>
  </section>

  <footer>Built for Fly.io Hack-mas 2026 &middot; runs on a Sprite &middot;
  uses a Sprites GitHub connector</footer>
</main>
<script>
  document.getElementById('rescan').addEventListener('click', async (event) => {{
    const button = event.currentTarget;
    button.disabled = true;
    button.textContent = 'Scanning...';
    try {{
      await fetch('/api/scan', {{ method: 'POST' }});
      window.location.reload();
    }} catch (error) {{
      button.disabled = false;
      button.textContent = 'Re-run scan';
    }}
  }});
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "BountyScout/1.0"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        verdicts, source_label = run_scan()
        if self.path in ("/", "/index.html"):
            page = render_dashboard(verdicts, source_label)
            self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/api/scan":
            payload = {
                "source": source_label,
                "qualified": sum(1 for v in verdicts if v.qualified),
                "total": len(verdicts),
                "results": [v.to_dict() for v in verdicts],
            }
            self._send(
                200,
                json.dumps(payload, indent=2).encode("utf-8"),
                "application/json; charset=utf-8",
            )
        elif self.path == "/api/report":
            report = render_report(verdicts, source_label)
            self._send(200, report.encode("utf-8"), "text/markdown; charset=utf-8")
        elif self.path == "/healthz":
            self._send(200, b"ok", "text/plain; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        if self.path == "/api/scan":
            self.do_GET()
        else:
            self._send(404, b"not found", "text/plain; charset=utf-8")

    def log_message(self, format: str, *args: object) -> None:
        pass  # keep demo logs clean


def serve(host: str = "0.0.0.0", port: int = 8080) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Bounty Scout listening on http://{host}:{port}", flush=True)
    server.serve_forever()
