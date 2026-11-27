"""BM25 的最小实现（教学 + 真实可用）。

设计：
- 输入是**已经分词好的 token 列表**，不绑定分词器；
- 建倒排索引，查询时只给 posting list 里的文档打分；
- IDF 默认用 Lucene 变体（恒正），可切到经典 Robertson 变体；
- 适合 32–几万条法规/条款；更大规模再上 WAND/BlockMax WAND。

公式：
score(D, Q) = Σ IDF(q_i) * (f(q_i, D) * (k1 + 1))
              / (f(q_i, D) + k1 * (1 - b + b * |D| / avgdl))
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class BM25Config:
    k1: float = 1.2          # 词频饱和速度：越大，词频影响越持久
    b: float = 0.75          # 长度归一化强度：0=不惩罚长文，1=完全按长度惩罚
    idf_variant: str = "lucene"  # lucene（恒正）| classic（可能为负）


class BM25Index:
    def __init__(self, docs: list[list[str]], config: BM25Config | None = None):
        self.config = config or BM25Config()
        self.docs = docs
        self.n_docs = len(docs)

        self.term_freqs: list[Counter[str]] = [Counter(doc) for doc in docs]
        self.doc_len: list[int] = [len(doc) for doc in docs]
        self.avgdl: float = sum(self.doc_len) / self.n_docs if self.n_docs else 0.0

        self.df: dict[str, int] = defaultdict(int)
        self.inverted: dict[str, list[int]] = defaultdict(list)

        for doc_id, tf in enumerate(self.term_freqs):
            for term in tf:
                self.df[term] += 1
                self.inverted[term].append(doc_id)

        self.idf: dict[str, float] = {term: self._idf(term) for term in self.df}

    def _idf(self, term: str) -> float:
        n = self.df.get(term, 0)
        if n == 0:
            return 0.0
        if self.config.idf_variant == "classic":
            return math.log((self.n_docs - n + 0.5) / (n + 0.5))
        # Lucene 变体：log(1 + ...)，保证非负
        return math.log(1 + (self.n_docs - n + 0.5) / (n + 0.5))

    def _norm(self, doc_id: int) -> float:
        if self.avgdl == 0:
            return 1.0
        return 1 - self.config.b + self.config.b * self.doc_len[doc_id] / self.avgdl

    def score(self, query_terms: list[str], doc_id: int) -> float:
        tf = self.term_freqs[doc_id]
        norm = self._norm(doc_id)
        total = 0.0

        for term in query_terms:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            idf = self.idf.get(term, 0.0)
            numerator = freq * (self.config.k1 + 1)
            denominator = freq + self.config.k1 * norm
            total += idf * numerator / denominator

        return total

    def search(self, query_terms: list[str], top_k: int = 5) -> list[tuple[int, float]]:
        """返回 [(doc_id, score)]，按分数降序；只给倒排索引命中的文档打分。"""
        candidates: set[int] = set()
        for term in query_terms:
            candidates.update(self.inverted.get(term, ()))

        scored = [(doc_id, self.score(query_terms, doc_id)) for doc_id in candidates]
        scored = [(doc_id, value) for doc_id, value in scored if value > 0]
        scored.sort(key=lambda item: (-item[1], item[0]))
        return scored[:top_k]
