import unittest
from datetime import datetime, timedelta, timezone

from bounty_scout.data import sample_opportunities
from bounty_scout.engine import Opportunity, evaluate, screen

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)


def base(**overrides) -> Opportunity:
    fields = dict(
        id="t",
        title="Test bounty",
        platform="Test",
        category="content",
        prize_usd=100,
        winners=1,
        submissions=10,
        deadline=NOW + timedelta(days=5),
        ai_allowed=True,
        escrow_status="funded",
    )
    fields.update(overrides)
    return Opportunity(**fields)


class TestEngine(unittest.TestCase):
    def test_qualifying_single_prize(self):
        verdict = evaluate(base(), now=NOW)
        self.assertTrue(verdict.qualified, verdict.reasons)
        self.assertGreater(verdict.score, 50)

    def test_qualifying_pool(self):
        verdict = evaluate(
            base(prize_usd=0, prize_pool_usd=1500, winners=10,
                 median_prize_usd=100, submissions=85),
            now=NOW,
        )
        self.assertTrue(verdict.qualified, verdict.reasons)

    def test_entry_fee_rejected(self):
        verdict = evaluate(base(entry_fee_usd=1.75), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("entry fee" in r for r in verdict.reasons))

    def test_staking_and_upfront_rejected(self):
        verdict = evaluate(
            base(staking_required=True, upfront_payment_required=True), now=NOW
        )
        self.assertFalse(verdict.qualified)
        self.assertEqual(len(verdict.reasons), 2)

    def test_human_only_rejected(self):
        verdict = evaluate(base(human_only=True, ai_allowed=False), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("HUMAN_ONLY" in r for r in verdict.reasons))

    def test_unknown_ai_policy_rejected(self):
        verdict = evaluate(base(ai_allowed=None), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("not confirmed" in r for r in verdict.reasons))

    def test_region_restriction_rejected(self):
        verdict = evaluate(base(eligible_regions=["Ukraine"]), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("Ukraine" in r for r in verdict.reasons))

    def test_china_excluded_rejected(self):
        verdict = evaluate(base(excluded_regions=["Mainland China"]), now=NOW)
        self.assertFalse(verdict.qualified)

    def test_unfunded_and_unconfirmed_rejected(self):
        for status in ("unfunded", "unconfirmed"):
            verdict = evaluate(base(escrow_status=status), now=NOW)
            self.assertFalse(verdict.qualified, status)

    def test_deadline_under_48h_rejected(self):
        verdict = evaluate(base(deadline=NOW + timedelta(hours=20)), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("48h" in r for r in verdict.reasons))

    def test_trading_category_rejected(self):
        verdict = evaluate(base(category="trading", submissions=5), now=NOW)
        self.assertFalse(verdict.qualified)

    def test_zero_prize_rejected(self):
        verdict = evaluate(base(prize_usd=0), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("$0" in r for r in verdict.reasons))

    def test_too_competitive_single_rejected(self):
        verdict = evaluate(base(submissions=500), now=NOW)
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("Too competitive" in r for r in verdict.reasons))

    def test_too_competitive_pool_rejected(self):
        verdict = evaluate(
            base(prize_usd=0, prize_pool_usd=1000, winners=30,
                 median_prize_usd=20, submissions=882),
            now=NOW,
        )
        self.assertFalse(verdict.qualified)
        self.assertTrue(any("Too competitive" in r for r in verdict.reasons))
        self.assertTrue(any("median" in r for r in verdict.reasons))

    def test_small_prize_rejected(self):
        verdict = evaluate(base(prize_usd=2, submissions=58), now=NOW)
        self.assertFalse(verdict.qualified)

    def test_open_ended_issue_needs_active_maintainer(self):
        verdict = evaluate(
            base(deadline=None, maintainer_active=False), now=NOW
        )
        self.assertFalse(verdict.qualified)
        verdict = evaluate(
            base(deadline=None, maintainer_active=True, competing_prs=0), now=NOW
        )
        self.assertTrue(verdict.qualified, verdict.reasons)
        verdict = evaluate(
            base(deadline=None, maintainer_active=True, competing_prs=2), now=NOW
        )
        self.assertFalse(verdict.qualified)

    def test_sample_dataset(self):
        verdicts = screen(sample_opportunities(NOW), now=NOW)
        qualified = [v for v in verdicts if v.qualified]
        # Only the two labelled demo fixtures qualify; every real
        # 2026-12-29 scan entry is rejected with at least one reason.
        self.assertEqual(len(qualified), 2)
        self.assertTrue(all(v.opportunity.demo_fixture for v in qualified))
        for verdict in verdicts:
            if not verdict.qualified:
                self.assertTrue(verdict.reasons, verdict.opportunity.id)


if __name__ == "__main__":
    unittest.main()
