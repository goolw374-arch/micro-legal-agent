"""层级切分测试：有顶层编号时，子项归入父节。"""

from __future__ import annotations

import unittest

from app.parsing.segmenter import split_clauses

TOP_AND_SUB = """房屋租赁合同
出租方：甲
承租方：乙

一、房屋地址
某市某区某路 1 号

二、租赁期限及约定
1、租期自 2026 年 1 月 1 日至 2026 年 12 月 31 日。
2、租金每月 1000 元，押金 1000 元。
3、乙方不得转租。

三、维修
1、自然损坏由甲方维修。
2、人为损坏由乙方维修。

四、其他
本合同一式两份。
"""

ONLY_SUB = """1、房屋地址某市某区。
2、租金每月 1000 元，押金 1000 元。
3、维修由甲方负责。
"""

ARTICLE_AND_SUB = """第一条 房屋地址
某市某区。
1、地址细节一。
2、地址细节二。
第二条 租金
每月 1000 元。
"""


class HierarchyTest(unittest.TestCase):
    def test_sub_items_are_grouped_under_parent(self) -> None:
        clauses = split_clauses(TOP_AND_SUB)
        headings = [clause.heading for clause in clauses]

        self.assertFalse(any(heading.startswith("1、") for heading in headings))
        self.assertEqual(len(clauses), 5)

        section_two = next(clause for clause in clauses if "租赁期限" in clause.heading)
        self.assertIn("押金", section_two.text)
        self.assertIn("1、", section_two.text)
        self.assertIn("3、", section_two.text)

    def test_only_sub_items_still_split(self) -> None:
        clauses = split_clauses(ONLY_SUB)
        self.assertEqual(len(clauses), 3)
        self.assertTrue(clauses[0].heading.startswith("1、"))

    def test_article_headings_with_sub_items(self) -> None:
        clauses = split_clauses(ARTICLE_AND_SUB)
        self.assertEqual(len(clauses), 2)
        self.assertIn("地址细节一", clauses[0].text)
        self.assertIn("地址细节二", clauses[0].text)


if __name__ == "__main__":
    unittest.main()
