"""合同 vs 聊天：冲突检测的单元测试。"""

from __future__ import annotations

import unittest

from app.domain.evidence import (
    Commitment,
    ContractPosition,
    detect_conflicts,
    positions_from_report,
    summary,
)

REPORT = {
    "findings": [
        {
            "category_id": "repair",
            "severity": "high",
            "title": "维修责任整体转给租客",
            "clause_index": 6,
        },
        {
            "category_id": "deposit",
            "severity": "medium",
            "title": "押金退还期限过长（30天）",
            "clause_index": 4,
        },
        {
            "category_id": "rent",
            "severity": "high",
            "title": "甲方可单方调整租金",
            "clause_index": 3,
        },
    ]
}

COMMITMENTS = [
    Commitment("repair", "房东", "landlord_repairs", "家电坏了找我，我负责修", gaps=("对方微信未实名",)),
    Commitment("deposit", "房东", "return_on_checkout", "退租当天退押金", gaps=("只有截图",)),
    Commitment("rent", "房东", "fixed", "两年内不涨租", strength="weak"),
]


class EvidenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.positions = positions_from_report(REPORT)
        self.conflicts = detect_conflicts(self.positions, COMMITMENTS)

    def test_positions_from_report(self) -> None:
        self.assertEqual(self.positions["repair"].stance, "tenant_repairs")
        self.assertEqual(self.positions["deposit"].stance, "return_30d")
        self.assertEqual(self.positions["rent"].stance, "landlord_unilateral")

    def test_levels(self) -> None:
        levels = {c.topic: c.level for c in self.conflicts}
        self.assertEqual(levels["repair"], "red")
        self.assertEqual(levels["deposit"], "yellow")
        self.assertEqual(levels["rent"], "red")

    def test_summary(self) -> None:
        self.assertEqual(summary(self.conflicts), {"red": 2, "yellow": 1, "green": 0})

    def test_suggestion_mentions_identity_gap(self) -> None:
        repair = next(c for c in self.conflicts if c.topic == "repair")
        self.assertIn("未实名", repair.suggestion)

    def test_green_when_same(self) -> None:
        conflicts = detect_conflicts(
            {"rent": ContractPosition("rent", "fixed", 3, "low")},
            [Commitment("rent", "房东", "fixed", "不涨租")],
        )
        self.assertEqual(conflicts[0].level, "green")


if __name__ == "__main__":
    unittest.main()
