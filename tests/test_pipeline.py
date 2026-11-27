"""端到端冒烟测试：切分 → 规则 → 报告。"""

from __future__ import annotations

import unittest
from pathlib import Path

from app.domain.rules import analyze, extract_facts
from app.parsing.loader import load_text
from app.parsing.segmenter import split_clauses

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "samples" / "sample_contract.txt"


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = load_text(SAMPLE)
        cls.clauses = split_clauses(cls.text)
        cls.report = analyze(cls.clauses)

    def test_segments_numbered_clauses(self) -> None:
        self.assertGreaterEqual(len(self.clauses), 10)
        self.assertTrue(any("押金" in clause.text for clause in self.clauses))

    def test_detects_missing_handover(self) -> None:
        categories = {finding.category_id for finding in self.report.findings}
        self.assertIn("handover", categories)

    def test_detects_repair_shift(self) -> None:
        self.assertTrue(
            any(
                finding.category_id == "repair" and finding.severity == "high"
                for finding in self.report.findings
            )
        )

    def test_detects_unilateral_rent_increase(self) -> None:
        titles = " ".join(finding.title for finding in self.report.findings)
        self.assertIn("单方调整租金", titles)

    def test_score_in_range(self) -> None:
        self.assertGreaterEqual(self.report.score, 10)
        self.assertLessEqual(self.report.score, 100)

    def test_extract_facts(self) -> None:
        facts = extract_facts(self.text)
        self.assertEqual(facts.get("月租金"), "4500 元")
        self.assertEqual(facts.get("押金倍数"), "2.0 个月")


if __name__ == "__main__":
    unittest.main()
