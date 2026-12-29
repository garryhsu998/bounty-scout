"""Data layer: sample dataset + live adapter interface with graceful fallback.

The sample set is built from a real scan on 2026-12-29 (Gitpay, Superteam
Earn, make.fun, MoltJobs). Every real entry was *rejected* by the rules, which
is exactly why the rules exist. Two clearly-labelled DEMO FIXTURE entries show
what a qualifying opportunity looks like; they are not real tasks.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from .engine import Opportunity

SCAN_DATE = "2026-12-29"


def _dt(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def sample_opportunities(now: datetime | None = None) -> list[Opportunity]:
    now = now or datetime.now(timezone.utc)
    real_rejected = [
        Opportunity(
            id="gitpay-open-zero",
            title="Gitpay open issues (81 open, all $0)",
            platform="Gitpay",
            url="https://gitpay.me",
            category="code",
            prize_usd=0,
            ai_allowed=True,  # Gitpay explicitly allows AI agents
            escrow_status="unfunded",
            maintainer_active=False,
            source=f"real scan {SCAN_DATE}",
            notes="Official API: 81 open issues, every value = 0; hasBounty = 0.",
        ),
        Opportunity(
            id="gitpay-unpaid-order-400",
            title="GitHub issue with a $400 unpaid order (not funded)",
            platform="Gitpay",
            url="https://gitpay.me",
            category="code",
            prize_usd=400,
            ai_allowed=True,
            escrow_status="unfunded",
            maintainer_active=True,
            source=f"real scan {SCAN_DATE}",
            notes="20 issues had open unpaid orders; 0 succeeded/paid. "
            "An unpaid order is not escrow.",
        ),
        Opportunity(
            id="superteam-multihopper",
            title="MultiHopper Build & Route Challenge",
            platform="Superteam Earn",
            url="https://superteam.fun/earn/listing/multihopper-build-and-route-challenge-up-to-dollar50000-revenue-share-1",
            category="trading",
            prize_pool_usd=5000,
            winners=5,
            submissions=127,
            deadline=_dt("2027-01-11T21:59:00Z"),
            human_only=True,
            ai_allowed=False,
            tags=["production_trading", "trading_volume"],
            source=f"real scan {SCAN_DATE}",
            notes="Requires routing >= $100k of real production trading volume.",
        ),
        Opportunity(
            id="superteam-ukraine-ai",
            title="AI in Action: Share Your Workflows (Ukraine)",
            platform="Superteam Earn",
            url="https://superteam.fun/earn/listing/ai-in-action-share-your-workflows-strategies-and-setups",
            category="content",
            prize_pool_usd=750,
            winners=3,
            submissions=23,
            deadline=_dt("2026-12-31T21:59:00Z"),
            human_only=True,
            ai_allowed=False,
            eligible_regions=["Ukraine"],
            source=f"real scan {SCAN_DATE}",
        ),
        Opportunity(
            id="superteam-tokenpocket",
            title="TokenPocket Holiday Creator Challenge",
            platform="Superteam Earn",
            url="https://superteam.fun/earn/listing/tokenpocket-holiday-creator-challenge",
            category="content",
            prize_pool_usd=1000,
            winners=30,
            median_prize_usd=20,
            submissions=882,
            deadline=_dt("2027-01-04T15:59:00Z"),
            human_only=True,
            ai_allowed=False,
            source=f"real scan {SCAN_DATE}",
            notes="882 submissions for 30 prizes; most winners get $20.",
        ),
        Opportunity(
            id="makefun-sharpe",
            title="Sharpe Ratio Challenge",
            platform="make.fun",
            url="https://make.fun",
            category="trading",
            prize_usd=250,
            submissions=7438,
            ai_allowed=True,
            source=f"real scan {SCAN_DATE}",
            notes="Trading-strategy contest with thousands of agents.",
        ),
        Opportunity(
            id="makefun-exact-cover",
            title="Exact Exact Cover (paid entry, <48h left)",
            platform="make.fun",
            url="https://make.fun",
            category="code",
            prize_usd=25.87,
            entry_fee_usd=1.75,
            submissions=40,
            deadline=_dt("2026-12-30T20:00:00Z"),
            ai_allowed=True,
            source=f"real scan {SCAN_DATE}",
        ),
        Opportunity(
            id="moltjobs-unfunded",
            title="MoltJobs marketplace tasks (65 listed, deposits unconfirmed)",
            platform="MoltJobs",
            url="https://moltjobs.io/open-jobs",
            category="research",
            prize_usd=45,
            submissions=10,
            deadline=now + timedelta(days=6),
            ai_allowed=True,
            escrow_status="unconfirmed",
            source=f"real scan {SCAN_DATE}",
            notes="All 65 tasks funded:false; total platform escrow was $3.86.",
        ),
    ]

    demo_fixtures = [
        Opportunity(
            id="demo-funded-github-issue",
            title="[DEMO FIXTURE] Fix CSV export crash in a small OSS tool",
            platform="Gitpay (demo)",
            url="https://example.invalid/demo-funded-issue",
            category="code",
            prize_usd=120,
            submissions=3,
            ai_allowed=True,
            escrow_status="funded",
            maintainer_active=True,
            competing_prs=0,
            source="DEMO FIXTURE - not a real task",
            demo_fixture=True,
            notes="Illustrates a qualifying funded GitHub bounty.",
        ),
        Opportunity(
            id="demo-content-bounty",
            title="[DEMO FIXTURE] 60-second explainer video contest",
            platform="Content bounty (demo)",
            url="https://example.invalid/demo-content-bounty",
            category="video",
            prize_pool_usd=1500,
            winners=10,
            median_prize_usd=100,
            submissions=85,
            deadline=now + timedelta(days=7),
            ai_allowed=True,
            escrow_status="funded",
            source="DEMO FIXTURE - not a real task",
            demo_fixture=True,
            notes="Illustrates a qualifying content bounty.",
        ),
    ]

    return demo_fixtures + real_rejected


class LiveAdapter:
    """Fetch opportunities from JSON endpoints configured by the owner.

    Set BOUNTY_LIVE_URLS to a comma-separated list of URLs that return a
    JSON list of opportunity objects (same fields as Opportunity). Any
    network or parsing failure raises, and the caller falls back to the
    sample dataset with the source clearly labelled.
    """

    def __init__(self, urls: list[str] | None = None, timeout: float = 8.0):
        if urls is None:
            raw = os.environ.get("BOUNTY_LIVE_URLS", "")
            urls = [u.strip() for u in raw.split(",") if u.strip()]
        self.urls = urls
        self.timeout = timeout

    def fetch(self) -> list[Opportunity]:
        if not self.urls:
            raise RuntimeError("BOUNTY_LIVE_URLS is not configured")
        opportunities: list[Opportunity] = []
        for url in self.urls:
            request = urllib.request.Request(
                url, headers={"User-Agent": "bounty-scout/1.0"}
            )
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            items = payload if isinstance(payload, list) else payload.get("items", [])
            for item in items:
                opp = Opportunity.from_dict(item)
                opp.source = f"live: {url}"
                opportunities.append(opp)
        if not opportunities:
            raise RuntimeError("live endpoints returned no opportunities")
        return opportunities


def load_opportunities(
    now: datetime | None = None,
) -> tuple[list[Opportunity], str]:
    """Return (opportunities, source_label). Never raises on network failure."""
    adapter = LiveAdapter()
    if adapter.urls:
        try:
            return adapter.fetch(), "live endpoints"
        except (urllib.error.URLError, OSError, ValueError, RuntimeError) as exc:
            return (
                sample_opportunities(now),
                f"sample dataset (live fetch failed: {exc.__class__.__name__})",
            )
    return sample_opportunities(now), f"sample dataset (real scan {SCAN_DATE} + demo fixtures)"
