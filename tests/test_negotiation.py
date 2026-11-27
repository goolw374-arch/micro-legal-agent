from __future__ import annotations

import unittest
from types import SimpleNamespace

from app.review.negotiation import fallback_messages, generate_negotiation

FINDINGS = [
    {
        "title": "押金退还未约定时限",
        "severity": "medium",
        "advice": "改为交接后 3–7 个工作日内退还。",
        "quote": "验收无误后退还押金",
        "law_refs": ["民法典第585条"],
    }
]


class FakeClient:
    def __init__(self, data: dict):
        self.data = data

    def complete_json(self, system: str, user: str):
        return SimpleNamespace(data=self.data, model="fake")


class NegotiationTest(unittest.TestCase):
    def test_generates_three_messages(self) -> None:
        data = {
            "messages": [
                {"tone": "friendly", "text": "您好，押金退还时间能补一下吗？"},
                {"tone": "firm", "text": "建议改为交接后 7 个工作日内退还。"},
                {"tone": "fallback", "text": "如果不能改，我可能需要再考虑。"},
            ]
        }
        result = generate_negotiation(FINDINGS, FakeClient(data))
        self.assertEqual(len(result["messages"]), 3)
        self.assertEqual(result["model"], "fake")

    def test_invalid_response_falls_back(self) -> None:
        result = generate_negotiation(FINDINGS, FakeClient({"messages": []}))
        self.assertEqual(len(result["messages"]), 3)
        self.assertEqual(result["model"], "fallback")

    def test_empty_findings_falls_back(self) -> None:
        result = generate_negotiation([], FakeClient({"messages": []}))
        self.assertEqual(result["model"], "fallback")
        self.assertEqual(len(fallback_messages([])), 3)


if __name__ == "__main__":
    unittest.main()
