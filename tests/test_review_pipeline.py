"""审查链路测试：不联网，验证切分、核对、合并。"""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from app.review.pipeline import ReviewConfig, review_contract
from app.review.text import cn_to_int, normalize
from app.review.verifier import parse_ref, verify_quote

ROOT = Path(__file__).resolve().parents[1]
LAW = ROOT / "data/laws/national/civil_code_lease.jsonl"

CONTRACT = """房屋租赁合同
出租方：甲
承租方：乙

一、房屋地址
某市某区。

二、租赁期限
1、租期自2026年1月1日至2026年12月31日。
2、租金每月1000元，押金1000元，验收无误后退还。

三、维修
1、乙方因使用不当造成损坏的，由乙方负责维修。
"""


class FakeClient:
    def __init__(self, data: dict):
        self.data = data

    def complete_json(self, system: str, user: str):
        return SimpleNamespace(data=self.data)


class CapturingClient(FakeClient):
    def __init__(self, data: dict):
        super().__init__(data)
        self.prompts: list[str] = []

    def complete_json(self, system: str, user: str):
        self.prompts.append(user)
        return super().complete_json(system, user)


class TextTest(unittest.TestCase):
    def test_cn_to_int(self) -> None:
        self.assertEqual(cn_to_int("七百一十二"), 712)
        self.assertEqual(cn_to_int("七百零三"), 703)
        self.assertEqual(cn_to_int("十二"), 12)
        self.assertEqual(cn_to_int("712"), 712)

    def test_parse_ref(self) -> None:
        self.assertEqual(parse_ref("民法典第712条"), ("civil_code", 712))
        self.assertEqual(parse_ref("《中华人民共和国民法典》第七百一十二条"), ("civil_code", 712))
        self.assertEqual(parse_ref("价格法第12条"), (None, 12))

    def test_normalize_and_quote(self) -> None:
        self.assertEqual(normalize("甲方，应当 维修。"), "甲方应当维修")
        self.assertTrue(verify_quote("乙方因使用不当造成损坏", "如乙方因使用不当造成损坏的，由乙方负责维修。"))
        self.assertFalse(verify_quote("甲方负责维修", "乙方因使用不当造成损坏的，由乙方负责维修。"))


class PipelineTest(unittest.TestCase):
    def config(self, use_llm: bool) -> ReviewConfig:
        return ReviewConfig(law_path=LAW, use_llm=use_llm, max_clauses=10)

    def test_rule_only_review(self) -> None:
        result = review_contract(CONTRACT, config=self.config(use_llm=False))
        categories = {item.finding.category_id for item in result.findings}

        self.assertIn("handover", categories)
        self.assertIn("deposit", categories)
        self.assertIn("repair", categories)
        self.assertEqual(result.stats["llm_calls"], 0)
        self.assertLess(result.report.score, 100)

    def test_llm_finding_is_verified(self) -> None:
        data = {
            "findings": [
                {
                    "category_id": "use",
                    "severity": "medium",
                    "title": "测试用风险",
                    "quote": "乙方因使用不当造成损坏",
                    "reason": "测试",
                    "advice": "测试建议",
                    "law_refs": ["民法典第712条"],
                    "support": "出租人应当履行租赁物的维修义务",
                    "confidence": 0.9,
                }
            ]
        }
        result = review_contract(
            CONTRACT,
            client=FakeClient(data),
            config=self.config(use_llm=True),
        )
        finding = next(
            item
            for item in result.findings
            if item.finding.category_id == "use" and item.finding.clause_index == 3
        )

        self.assertTrue(finding.quote_verified)
        self.assertTrue(finding.citation_verified)
        self.assertTrue(finding.support_verified)
        self.assertEqual(finding.source, "llm")

    def test_preamble_and_names_are_not_sent_to_llm(self) -> None:
        client = CapturingClient({"findings": []})
        result = review_contract(
            CONTRACT,
            fields={
                "rent_monthly": 1000,
                "landlord": "陈文俊",
                "tenant": "黄志光",
                "phone": "13800138000",
            },
            client=client,
            config=self.config(use_llm=True),
        )
        joined = "\n".join(client.prompts)

        self.assertNotIn("陈文俊", joined)
        self.assertNotIn("13800138000", joined)
        self.assertIn("1000", joined)
        self.assertEqual(result.stats["llm_calls"], 3)
        self.assertNotIn("landlord", result.to_dict()["fields"])

    def test_bad_quote_and_citation_are_flagged(self) -> None:
        data = {
            "findings": [
                {
                    "category_id": "use",
                    "severity": "medium",
                    "title": "测试用风险",
                    "quote": "这句话不在条款里",
                    "reason": "测试",
                    "advice": "测试建议",
                    "law_refs": ["民法典第999条"],
                    "support": "这段原文也不存在",
                    "confidence": 0.5,
                }
            ]
        }
        result = review_contract(
            CONTRACT,
            client=FakeClient(data),
            config=self.config(use_llm=True),
        )
        finding = next(
            item for item in result.findings if item.finding.category_id == "use"
        )

        self.assertFalse(finding.quote_verified)
        self.assertFalse(finding.citation_verified)
        self.assertFalse(finding.support_verified)
        self.assertTrue(finding.finding.quote)


if __name__ == "__main__":
    unittest.main()
