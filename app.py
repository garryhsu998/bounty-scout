#!/usr/bin/env python3
"""Bounty Scout entry point.

Usage:
  python3 app.py serve [--host 0.0.0.0] [--port 8080]
  python3 app.py scan [--report sample_report.md] [--write-issue]
  python3 app.py issue          # dry-run: print the GitHub issue it would create

Environment:
  BOUNTY_REPO=owner/repo   target repo for the daily shortlist issue
  ALLOW_WRITE=1            actually create the issue (default: dry-run)
  BOUNTY_LIVE_URLS=...     comma-separated JSON endpoints for live data
  PORT=8080                default port for `serve`
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from bounty_scout.data import load_opportunities
from bounty_scout.engine import screen
from bounty_scout.github_issue import publish_issue
from bounty_scout.report import render_report
from bounty_scout.web import serve


def cmd_scan(args: argparse.Namespace) -> int:
    opportunities, source_label = load_opportunities()
    verdicts = screen(opportunities)
    qualified = [v for v in verdicts if v.qualified]
    print(f"Source: {source_label}")
    print(f"Qualified: {len(qualified)} / {len(verdicts)}")
    for verdict in verdicts:
        mark = "PASS" if verdict.qualified else "REJECT"
        print(f"[{mark}] ({verdict.score}/100) {verdict.opportunity.title}")
        for reason in verdict.reasons:
            print(f"       - {reason}")
    if args.report:
        with open(args.report, "w", encoding="utf-8") as handle:
            handle.write(render_report(verdicts, source_label))
        print(f"Report written to {args.report}")
    if args.write_issue:
        result = publish_issue(verdicts, source_label)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_issue(_args: argparse.Namespace) -> int:
    opportunities, source_label = load_opportunities()
    verdicts = screen(opportunities)
    # Force dry-run regardless of environment: this command is for preview.
    result = publish_issue(verdicts, source_label, allow_write=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    serve(host=args.host, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bounty Scout")
    sub = parser.add_subparsers(dest="command")

    serve_parser = sub.add_parser("serve", help="run the web demo")
    serve_parser.add_argument("--host", default="0.0.0.0")
    serve_parser.add_argument(
        "--port", type=int, default=int(os.environ.get("PORT", "8080"))
    )
    serve_parser.set_defaults(func=cmd_serve)

    scan_parser = sub.add_parser("scan", help="run one screening pass")
    scan_parser.add_argument("--report", default="")
    scan_parser.add_argument("--write-issue", action="store_true")
    scan_parser.set_defaults(func=cmd_scan)

    issue_parser = sub.add_parser("issue", help="preview the GitHub issue (dry-run)")
    issue_parser.set_defaults(func=cmd_issue)

    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
