"""BM25 实现的单元测试：排序、参数效果、边界。"""

from __future__ import annotations

import unittest

from app.rag.bm25 import BM25Config, BM25Index

# 4 条法条的简化 token 列表（真实系统用 jieba 分词）
DOCS = [
    ["租赁", "合同", "出租人", "交付", "承租人", "使用", "收益", "租金", "合同"],          # 703
    ["出租人", "应当", "履行", "租赁物", "维修", "义务", "当事人", "另有", "约定", "除外"],  # 712
    ["承租人", "租赁物", "维修", "请求", "出租人", "维修", "费用", "出租人", "负担",
     "维修", "义务", "承租人", "自行", "维修", "费用", "出租人", "负担"],                  # 713
    ["承租人", "出租人", "同意", "转租", "第三人", "损失", "赔偿"],                        # 716
]


class BM25Test(unittest.TestCase):
    def test_ranking_prefers_keyword_dense_article(self) -> None:
        index = BM25Index(DOCS)
        results = index.search(["维修", "义务"])
        self.assertEqual([doc_id for doc_id, _ in results], [2, 1])
        self.assertGreater(results[0][1], results[1][1])

    def test_unknown_term_returns_empty(self) -> None:
        index = BM25Index(DOCS)
        self.assertEqual(index.search(["空调"]), [])

    def test_empty_query_returns_empty(self) -> None:
        index = BM25Index(DOCS)
        self.assertEqual(index.search([]), [])

    def test_idf_is_positive_with_lucene_variant(self) -> None:
        index = BM25Index(DOCS)
        self.assertTrue(all(value >= 0 for value in index.idf.values()))

    def test_length_normalization_penalizes_long_docs(self) -> None:
        short = ["维修"]
        long = ["维修"] + ["填充"] * 20
        index = BM25Index([short, long])
        results = dict(index.search(["维修"]))
        self.assertGreater(results[0], results[1])

    def test_no_length_penalty_when_b_zero(self) -> None:
        short = ["维修"]
        long = ["维修"] + ["填充"] * 20
        index = BM25Index([short, long], BM25Config(b=0.0))
        results = dict(index.search(["维修"]))
        self.assertAlmostEqual(results[0], results[1], places=6)

    def test_tf_saturates(self) -> None:
        one = ["维修", "填充", "填充", "填充"]
        four = ["维修", "维修", "维修", "维修"]
        index = BM25Index([one, four])
        results = dict(index.search(["维修"]))
        self.assertGreater(results[1], results[0])
        self.assertLess(results[1], 4 * results[0])

    def test_k1_zero_makes_tf_binary(self) -> None:
        one = ["维修", "填充", "填充", "填充"]
        four = ["维修", "维修", "维修", "维修"]
        index = BM25Index([one, four], BM25Config(k1=0.0))
        results = dict(index.search(["维修"]))
        self.assertAlmostEqual(results[0], results[1], places=6)


if __name__ == "__main__":
    unittest.main()
