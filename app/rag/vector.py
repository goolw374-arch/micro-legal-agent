"""向量索引 v0：char 2–3 gram TF-IDF。

为什么不是 BGE：
- 当前环境没有 torch/fastembed，先做一个可用的稀疏向量召回；
- 接口保持 `search(text, top_k)`，后续可替换成 BGE-M3，不影响 LawIndex；
- 如果 scikit-learn 不可用，向量召回自动关闭，只走 BM25。
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
except ImportError:  # pragma: no cover - 只有缺依赖时走这里
    TfidfVectorizer = None


class TfidfVectorIndex:
    def __init__(self, docs: list[str]):
        self.docs = docs
        self.available = TfidfVectorizer is not None and bool(docs)
        self.vectorizer = None
        self.matrix = None

        if not self.available:
            return

        self.vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 3),
            max_features=50000,
            sublinear_tf=True,
            norm="l2",
        )
        self.matrix = self.vectorizer.fit_transform(docs)

    def search(self, text: str, top_k: int = 5) -> list[tuple[int, float]]:
        if not self.available:
            return []

        query = self.vectorizer.transform([text])
        scores = (self.matrix @ query.T).toarray().ravel()
        order = np.argsort(-scores)[:top_k]
        return [(int(index), float(scores[index])) for index in order if scores[index] > 0]

    def scores(self, text: str, doc_ids: list[int]) -> dict[int, float]:
        """只给指定候选打分，用于“向量重排 BM25 候选”，避免向量召回引入噪声。"""
        if not self.available or not doc_ids:
            return {}
        query = self.vectorizer.transform([text])
        scores = (self.matrix @ query.T).toarray().ravel()
        return {int(doc_id): float(scores[doc_id]) for doc_id in doc_ids}


def rrf(
    rankings: list[list[tuple[int, float]]],
    k: int = 60,
    top_k: int = 5,
) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion：多个召回列表按名次融合。"""
    scores: dict[int, float] = defaultdict(float)
    for ranking in rankings:
        for rank, (doc_id, _) in enumerate(ranking):
            scores[doc_id] += 1.0 / (k + rank + 1)
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return ordered[:top_k]
