"""Core screening engine for Bounty Scout.

The engine is deliberately conservative: an opportunity only qualifies when
every hard rule passes. Anything unknown (AI policy, region eligibility,
escrow status) is treated as a rejection with an explicit reason, because
the cost of a false positive is the owner's time and accounts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

EXCLUDED_CATEGORIES = {
    "trading",
    "prediction",
    "gambling",
    "social_boosting",
    "fake_engagement",
    "airdrop",
    "lottery_farming",
}

EXCLUDED_TAGS = {
    "trading_volume",
    "production_trading",
    "stake_required",
    "upfront_payment",
    "multi_account",
    "sybil",
}

CHINA_ALIASES = {"china", "mainland china", "cn", "china mainland", "prc"}

MIN_SINGLE_PRIZE_USD = 25.0
MAX_SINGLE_COMPETITORS = 100
MIN_POOL_USD = 500.0
MIN_WINNERS = 5
MAX_SUBMISSIONS_PER_WINNER = 20
MIN_MEDIAN_PRIZE_USD = 25.0
MIN_TIME_LEFT = timedelta(hours=48)


@dataclass
class Opportunity:
    id: str
    title: str
    platform: str
    url: str = ""
    category: str = "content"  # content | code | video | design | research | trading | ...
    prize_usd: float = 0.0  # single top prize
    prize_pool_usd: float = 0.0
    winners: int = 1
    median_prize_usd: float | None = None
    submissions: int = 0
    deadline: datetime | None = None
    entry_fee_usd: float = 0.0
    staking_required: bool = False
    upfront_payment_required: bool = False
    ai_allowed: bool | None = None  # None = policy not confirmed
    human_only: bool = False
    eligible_regions: list[str] | None = None  # None = global / not restricted
    excluded_regions: list[str] = field(default_factory=list)
    escrow_status: str = "not_applicable"  # funded | unfunded | unconfirmed | not_applicable
    maintainer_active: bool = False  # for GitHub issues without a deadline
    competing_prs: int = 0
    tags: list[str] = field(default_factory=list)
    source: str = "sample"
    demo_fixture: bool = False
    notes: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Opportunity":
        data = dict(data)
        deadline = data.get("deadline")
        if isinstance(deadline, str):
            data["deadline"] = parse_deadline(deadline)
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


def parse_deadline(value: str) -> datetime:
    text = value.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


@dataclass
class Verdict:
    opportunity: Opportunity
    qualified: bool
    reasons: list[str]  # rejection reasons (empty when qualified)
    highlights: list[str]  # positive signals, for display
    score: int  # 0-100, higher is better

    def to_dict(self) -> dict[str, Any]:
        opp = self.opportunity
        return {
            "id": opp.id,
            "title": opp.title,
            "platform": opp.platform,
            "url": opp.url,
            "category": opp.category,
            "prize_usd": opp.prize_usd,
            "prize_pool_usd": opp.prize_pool_usd,
            "winners": opp.winners,
            "submissions": opp.submissions,
            "deadline": opp.deadline.isoformat() if opp.deadline else None,
            "qualified": self.qualified,
            "reasons": self.reasons,
            "highlights": self.highlights,
            "score": self.score,
            "demo_fixture": opp.demo_fixture,
            "source": opp.source,
        }


def _region_rejection(opp: Opportunity) -> str | None:
    excluded = {r.strip().lower() for r in opp.excluded_regions}
    if excluded & CHINA_ALIASES:
        return "Region rules exclude mainland China residents"
    if opp.eligible_regions is not None:
        eligible = {r.strip().lower() for r in opp.eligible_regions}
        if eligible and not (eligible & CHINA_ALIASES) and "global" not in eligible:
            return (
                "Eligibility is restricted to "
                + ", ".join(opp.eligible_regions)
                + " (mainland China not included)"
            )
    return None


def _economics(opp: Opportunity) -> tuple[bool, list[str], list[str]]:
    """Return (passes, rejection reasons, highlights)."""
    reasons: list[str] = []
    highlights: list[str] = []

    single_path = (
        opp.prize_usd >= MIN_SINGLE_PRIZE_USD
        and opp.submissions <= MAX_SINGLE_COMPETITORS
    )
    pool_path = (
        opp.prize_pool_usd >= MIN_POOL_USD
        and opp.winners >= MIN_WINNERS
        and opp.submissions <= MAX_SUBMISSIONS_PER_WINNER * opp.winners
    )

    if single_path:
        highlights.append(
            f"Single prize ${opp.prize_usd:,.0f} with {opp.submissions} entrants"
        )
    if pool_path:
        highlights.append(
            f"Prize pool ${opp.prize_pool_usd:,.0f} across {opp.winners} winners, "
            f"{opp.submissions} submissions"
        )

    if not (single_path or pool_path):
        if opp.prize_usd <= 0 and opp.prize_pool_usd <= 0:
            reasons.append("No prize money attached ($0 bounty)")
        elif opp.prize_pool_usd >= MIN_POOL_USD and opp.winners < MIN_WINNERS:
            reasons.append(
                f"Only {opp.winners} winner(s) for a "
                f"${opp.prize_pool_usd:,.0f} pool (need >= {MIN_WINNERS} winners)"
            )
        elif opp.prize_pool_usd >= MIN_POOL_USD and opp.winners >= MIN_WINNERS:
            reasons.append(
                f"Too competitive: {opp.submissions} submissions for "
                f"{opp.winners} winners (limit ~{MAX_SUBMISSIONS_PER_WINNER}x winners)"
            )
        elif opp.prize_usd >= MIN_SINGLE_PRIZE_USD:
            reasons.append(
                f"Too competitive: {opp.submissions} entrants for a "
                f"${opp.prize_usd:,.0f} prize (limit ~{MAX_SINGLE_COMPETITORS})"
            )
        else:
            reasons.append(
                f"Prize too small: ${max(opp.prize_usd, opp.prize_pool_usd):,.0f} "
                f"(need a single prize >= ${MIN_SINGLE_PRIZE_USD:,.0f} or a pool "
                f">= ${MIN_POOL_USD:,.0f} with >= {MIN_WINNERS} winners)"
            )

    if (
        opp.median_prize_usd is not None
        and opp.median_prize_usd < MIN_MEDIAN_PRIZE_USD
        and not single_path
    ):
        reasons.append(
            f"Most winners would only get ~${opp.median_prize_usd:,.0f} "
            f"(median prize below ${MIN_MEDIAN_PRIZE_USD:,.0f})"
        )

    return (not reasons), reasons, highlights


def _score(opp: Opportunity, qualified: bool, reason_count: int) -> int:
    if not qualified:
        return max(0, 40 - 12 * reason_count)
    prize = max(opp.prize_usd, opp.prize_pool_usd / max(opp.winners, 1))
    prize_points = min(45, int(prize / 10))
    competition = opp.submissions / max(opp.winners, 1)
    competition_points = max(0, 30 - int(competition))
    escrow_points = 15 if opp.escrow_status == "funded" else 8
    ai_points = 10 if opp.ai_allowed else 0
    return min(100, prize_points + competition_points + escrow_points + ai_points)


def evaluate(opp: Opportunity, now: datetime | None = None) -> Verdict:
    now = now or datetime.now(timezone.utc)
    reasons: list[str] = []
    highlights: list[str] = []

    # --- Money in: never pay to play -------------------------------------
    if opp.entry_fee_usd > 0:
        reasons.append(f"Charges an entry fee (${opp.entry_fee_usd:,.2f})")
    if opp.staking_required:
        reasons.append("Requires staking")
    if opp.upfront_payment_required:
        reasons.append("Requires upfront spending")

    # --- Category / tags --------------------------------------------------
    if opp.category in EXCLUDED_CATEGORIES:
        reasons.append(f"Excluded category: {opp.category}")
    bad_tags = sorted(set(opp.tags) & EXCLUDED_TAGS)
    for tag in bad_tags:
        reasons.append(f"Excluded requirement: {tag.replace('_', ' ')}")

    # --- AI policy ---------------------------------------------------------
    if opp.human_only:
        reasons.append("Marked HUMAN_ONLY (AI assistance not allowed)")
    elif opp.ai_allowed is False:
        reasons.append("AI assistance is prohibited")
    elif opp.ai_allowed is None:
        reasons.append("AI-assistance policy not confirmed")
    else:
        highlights.append("AI assistance explicitly allowed")

    # --- Region ------------------------------------------------------------
    region_reason = _region_rejection(opp)
    if region_reason:
        reasons.append(region_reason)
    else:
        highlights.append("No mainland-China exclusion found")

    # --- Escrow ------------------------------------------------------------
    if opp.escrow_status == "unfunded":
        reasons.append("Prize is not funded/escrowed (payment is only a promise)")
    elif opp.escrow_status == "unconfirmed":
        reasons.append("Escrow/deposit unconfirmed")
    elif opp.escrow_status == "funded":
        highlights.append("Prize money is funded/escrowed")

    # --- Deadline ----------------------------------------------------------
    if opp.deadline is not None:
        remaining = opp.deadline - now
        if remaining < MIN_TIME_LEFT:
            hours = remaining.total_seconds() / 3600
            if hours < 0:
                reasons.append("Deadline already passed")
            else:
                reasons.append(
                    f"Only {hours:.0f}h left (need at least 48h to do good work)"
                )
        else:
            highlights.append(f"{remaining.days} days left to deliver")
    else:
        # Open-ended GitHub issues are only worth it when a maintainer is
        # around and nobody else is already solving it.
        if not opp.maintainer_active:
            reasons.append("No deadline and maintainer is not recently active")
        if opp.competing_prs > 0:
            reasons.append(f"{opp.competing_prs} competing PR(s) already open")
        if opp.maintainer_active and opp.competing_prs == 0:
            highlights.append("Maintainer active, no competing PRs")

    # --- Economics ---------------------------------------------------------
    _, econ_reasons, econ_highlights = _economics(opp)
    reasons.extend(econ_reasons)
    highlights.extend(econ_highlights)

    qualified = not reasons
    return Verdict(
        opportunity=opp,
        qualified=qualified,
        reasons=reasons,
        highlights=highlights,
        score=_score(opp, qualified, len(reasons)),
    )


def screen(
    opportunities: list[Opportunity], now: datetime | None = None
) -> list[Verdict]:
    verdicts = [evaluate(opp, now=now) for opp in opportunities]
    # Qualified first (best score first), then rejected (fewest reasons first).
    return sorted(
        verdicts,
        key=lambda v: (not v.qualified, -v.score if v.qualified else len(v.reasons)),
    )
