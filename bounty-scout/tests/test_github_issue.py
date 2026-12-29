import json
import unittest
from datetime import datetime, timedelta, timezone

from bounty_scout.engine import Opportunity, screen
from bounty_scout.github_issue import (
    build_issue,
    extract_gateway,
    publish_issue,
)

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)


def verdicts():
    opp = Opportunity(
        id="t",
        title="Demo task",
        platform="Test",
        prize_usd=100,
        submissions=5,
        deadline=NOW + timedelta(days=5),
        ai_allowed=True,
        escrow_status="funded",
        demo_fixture=True,
    )
    return screen([opp], now=NOW)


class TestExtractGateway(unittest.TestCase):
    def test_dict_connected(self):
        payload = {"match": "connected", "gateway_base_url": "https://gw.example/"}
        self.assertEqual(extract_gateway(payload), "https://gw.example")

    def test_list_skips_unconnected(self):
        payload = [
            {"match": "available", "gateway_base_url": "https://no.example"},
            {"match": "connected", "gateway_base_url": "https://gw.example"},
        ]
        self.assertEqual(extract_gateway(payload), "https://gw.example")

    def test_wrapped_connectors(self):
        payload = {
            "connectors": [
                {"match": "connected", "gateway_base_url": "https://gw.example"}
            ]
        }
        self.assertEqual(extract_gateway(payload), "https://gw.example")

    def test_none_when_not_connected(self):
        self.assertIsNone(extract_gateway({"match": "available"}))
        self.assertIsNone(extract_gateway("nonsense"))


class TestPublishIssue(unittest.TestCase):
    def test_dry_run_by_default(self):
        result = publish_issue(verdicts(), "test", repo="owner/repo",
                               allow_write=False)
        self.assertEqual(result["mode"], "dry-run")
        self.assertIn("Bounty Scout shortlist", result["issue"]["title"])

    def test_blocked_without_gateway(self):
        result = publish_issue(
            verdicts(), "test", repo="owner/repo", allow_write=True, gateway=""
        )
        # gateway="" is falsy, so discovery runs; in a non-Sprite test env it
        # finds nothing and reports blocked instead of writing.
        self.assertEqual(result["mode"], "blocked")

    def test_write_uses_gateway_without_auth_header(self):
        captured = {}

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return json.dumps(
                    {"html_url": "https://github.com/owner/repo/issues/1",
                     "number": 1}
                ).encode()

        def fake_opener(request, timeout=0):
            captured["url"] = request.full_url
            captured["headers"] = dict(request.header_items())
            captured["body"] = json.loads(request.data.decode())
            return FakeResponse()

        result = publish_issue(
            verdicts(),
            "test",
            repo="owner/repo",
            allow_write=True,
            gateway="https://gw.example",
            opener=fake_opener,
        )
        self.assertEqual(result["mode"], "created")
        self.assertEqual(
            captured["url"], "https://gw.example/repos/owner/repo/issues"
        )
        header_names = {name.lower() for name in captured["headers"]}
        self.assertNotIn("authorization", header_names)
        self.assertIn("title", captured["body"])

    def test_issue_body_labels_demo_and_safety(self):
        issue = build_issue(verdicts(), "test")
        self.assertIn("DEMO FIXTURE", issue["body"])
        self.assertIn("owner personally", issue["body"])


if __name__ == "__main__":
    unittest.main()
