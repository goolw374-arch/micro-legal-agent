"""引用与原文核对。

这是「LLM 负责判断、代码负责核对」的落点：
- quote 必须是条款原文的连续片段；
- support 必须能在条款或给定法条里找到；
- law_ref 必须能在本地法规语料里查到。
"""

from __future__ import annotations

import re

from ..domain.taxonomy import CATEGORY_LAW_HINTS
from ..rag.bm25 import BM25Index
from ..rag.schema import LawArticle
from ..rag.semantic import SemanticLawIndex
from ..rag.vector import TfidfVectorIndex
from .text import cn_to_int, normalize, tokenize


def parse_ref(ref: str) -> tuple[str, int] | None:
    """解析「民法典第712条」/「第712条」。

    目前语料按 law_id 存；地方条例/司法解释也支持别名。
    解析不到对应 law_id 时返回 (None, no)，核对时会判为未验证。
    """
    text = (ref or "").strip()
    match = re.search(r"第([零〇一二三四五六七八九十百千\d]+)条", text)
    if not match:
        return None
    article_no = cn_to_int(match.group(1))
    if article_no <= 0:
        return None

    aliases = (
        ("北京市住房租赁条例", "beijing_rental_regulation"),
        ("上海市住房租赁条例", "shanghai_rental_regulation"),
        ("广州市房屋租赁管理规定", "guangzhou_housing_rental_regulation"),
        ("住房租赁条例", "housing_rental_regulation_2025"),
        ("合同编通则", "contract_general_interpretation_2023"),
        ("城镇房屋租赁", "lease_interpretation_2020"),
        ("民法典", "civil_code"),
    )
    for alias, law_id in aliases:
        if alias in text:
            return law_id, article_no
    return None, article_no


class LawIndex:
    def __init__(self, articles: list[LawArticle]):
        self.articles = articles
        self.by_key = {(article.law_id, article.article_no): article for article in articles}
        docs = [tokenize(article.text) for article in articles]
        self.bm25 = BM25Index(docs)
        self.vector = TfidfVectorIndex([article.text for article in articles])
        self.semantic = SemanticLawIndex(articles)

    def get(self, law_id: str | None, article_no: int) -> LawArticle | None:
        if not law_id:
            return None
        return self.by_key.get((law_id, article_no))

    def get_key(self, key: str) -> LawArticle | None:
        try:
            law_id, article_no = key.split(":", 1)
            return self.get(law_id, int(article_no))
        except (ValueError, TypeError):
            return None

    def has_ref(self, ref: str) -> bool:
        parsed = parse_ref(ref)
        if not parsed:
            return False
        return self.get(*parsed) is not None

    def search_with_hints(
        self,
        text: str,
        categories: list[str],
        top_k: int = 4,
        use_vector: bool = False,
    ) -> list[LawArticle]:
        """先放分类 curated 法条，再用 BM25 补足。"""
        picked: list[LawArticle] = []
        seen: set[tuple[str, int]] = set()
        for category in categories:
            for key in CATEGORY_LAW_HINTS.get(category, ()):
                article = self.get_key(key)
                if article is None:
                    continue
                identity = (article.law_id, article.article_no)
                if identity in seen:
                    continue
                seen.add(identity)
                picked.append(article)

        for article in self.search(text, top_k=top_k * 2, use_vector=use_vector):
            identity = (article.law_id, article.article_no)
            if identity in seen:
                continue
            seen.add(identity)
            picked.append(article)

        return picked[:top_k]

    def search(self, text: str, top_k: int = 4, use_vector: bool = False) -> list[LawArticle]:
        tokens = tokenize(text)
        candidates = self.bm25.search(tokens, top_k=top_k * 3 if use_vector else top_k)
        if not candidates:
            return []
        if not use_vector:
            return [self.articles[doc_id] for doc_id, _ in candidates[:top_k]]

        vector_scores = self.vector.scores(text, [doc_id for doc_id, _ in candidates])
        if self.semantic.available:
            vector_scores = self.semantic.scores(text, [doc_id for doc_id, _ in candidates])
        max_bm25 = max(score for _, score in candidates) or 1.0

        # BM25 为主，向量只做重排；不让向量新增候选，避免词形噪声
        ranked = sorted(
            candidates,
            key=lambda item: -(
                item[1] / max_bm25 + 0.35 * vector_scores.get(item[0], 0.0)
            ),
        )
        return [self.articles[doc_id] for doc_id, _ in ranked[:top_k]]


def verify_quote(quote: str, clause_text: str) -> bool:
    source = normalize(clause_text)
    target = normalize(quote)
    return bool(target) and target in source


def verify_support(support: str, clause_text: str, articles: list[LawArticle]) -> bool:
    target = normalize(support)
    if not target:
        return False
    if target in normalize(clause_text):
        return True
    return any(target in normalize(article.text) for article in articles)
