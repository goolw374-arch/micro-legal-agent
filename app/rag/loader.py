"""法规语料的读取与生效日过滤。

v0 只做确定性查询；BM25/向量检索在 11/26 接入。
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .schema import LawArticle


def load_law_articles(path: str | Path) -> list[LawArticle]:
    articles: list[LawArticle] = []
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                articles.append(LawArticle.from_dict(json.loads(line)))
    return articles


def filter_effective(articles: list[LawArticle], on_date: date) -> list[LawArticle]:
    """只保留在 `on_date` 有效的版本。

    规则：effective_from <= on_date < effective_to（effective_to=None 表示现行）。
    """
    return [
        article
        for article in articles
        if article.effective_from <= on_date
        and (article.effective_to is None or on_date < article.effective_to)
    ]


def find_article(
    articles: list[LawArticle],
    law_id: str,
    article_no: int,
    on_date: date,
) -> LawArticle | None:
    for article in filter_effective(articles, on_date):
        if article.law_id == law_id and article.article_no == article_no:
            return article
    return None


def search_text(articles: list[LawArticle], keyword: str) -> list[LawArticle]:
    """占位检索：子串匹配。正式版用 BM25 + 向量 + 重排。"""
    return [article for article in articles if keyword in article.text]
