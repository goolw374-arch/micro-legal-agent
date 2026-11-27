"""法规语料：版本化条文、生效日过滤、引用查询。"""

from .loader import filter_effective, find_article, load_law_articles, search_text
from .schema import LawArticle

__all__ = [
    "LawArticle",
    "load_law_articles",
    "filter_effective",
    "find_article",
    "search_text",
]
