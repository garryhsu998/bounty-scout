"""Markdown scan report generation."""

from __future__ import annotations

from datetime import datetime, timezone

from .engine import Verdict
from .github_issue import build_issue

RULES = [
    "Free to enter: no entry fee, no staking, no upfront spending",
    "At least 48 hours left before the deadline",
    "AI assistance explicitly allowed (HUMAN_ONLY is rejected)",
    "Mainland China residents not excluded by region rules",
    "Economics: single prize >= $25 with <= ~100 entrants, OR prize pool "
    ">= $500 with >= 5 winners and submissions <= ~20x winners",
    "Escrow must be confirmed: unfunded promises and unconfirmed deposits "
    "are rejected",
    "Excluded: trading, prediction, gambling, social boosting, airdrops, "
    "multi-account farming",
]


def render_report(verdicts: list[Verdict], source_label: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    qualified = [v for v in verdicts if v.qualified]
    issue = build_issue(verdicts, source_label)
    lines = [
        "# Bounty Scout - scan report",
        "",
        f"- Generated: {now}",
        f"- Source: {source_label}",
        f"- Qualified: {len(qualified)} / {len(verdicts)}",
        "",
        "## Screening rules",
        "",
        *[f"- {rule}" for rule in RULES],
        "",
        "## Shortlist",
        "",
        issue["body"],
        "",
    ]
    return "\n".join(lines)
