"""法规语料的加载、生效日过滤与查询测试。"""

from __future__ import annotations

import unittest
from datetime import date
from pathlib import Path

from app.rag import filter_effective, find_article, load_law_articles, search_text

DATA = Path(__file__).resolve().parents[1] / "data" / "laws" / "national" / "civil_code_lease.jsonl"


class LawCorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.articles = load_law_articles(DATA)

    def test_count_and_range(self) -> None:
        numbers = [article.article_no for article in self.articles]
        self.assertEqual(len(numbers), 32)
        self.assertEqual(numbers, list(range(703, 735)))

    def test_article_712_text(self) -> None:
        article = find_article(self.articles, "civil_code", 712, date(2026, 12, 10))
        self.assertIsNotNone(article)
        self.assertIn("维修义务", article.text)
        self.assertIn("另有约定", article.text)

    def test_effective_filter(self) -> None:
        self.assertEqual(len(filter_effective(self.articles, date(2026, 12, 10))), 32)
        self.assertEqual(len(filter_effective(self.articles, date(2020, 12, 31))), 0)

    def test_find_article_respects_effective_date(self) -> None:
        self.assertIsNotNone(find_article(self.articles, "civil_code", 712, date(2021, 1, 1)))
        self.assertIsNone(find_article(self.articles, "civil_code", 712, date(2020, 12, 31)))

    def test_search_text(self) -> None:
        hits = search_text(self.articles, "维修")
        numbers = {article.article_no for article in hits}
        self.assertIn(712, numbers)
        self.assertIn(713, numbers)

    def test_all_seed_articles_need_review(self) -> None:
        self.assertTrue(all(article.needs_review for article in self.articles))


if __name__ == "__main__":
    unittest.main()
