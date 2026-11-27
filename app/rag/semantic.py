"""BGE 语义向量索引（可选）。

- 依赖 fastembed + 预生成的 `data/laws/embeddings/bge_small_zh.npy`；
- 没装 fastembed / 没生成向量时自动不可用，LawIndex 会退回 TF-IDF/BM25；
- 只在 BM25 候选上做重排，不让语义召回新增噪声候选。
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

try:
    from fastembed import TextEmbedding
except ImportError:  # pragma: no cover
    TextEmbedding = None

ROOT = Path(__file__).resolve().parents[2]
EMBEDDING_DIR = ROOT / "data/laws/embeddings"
CACHE_DIR = ROOT / "data/cache/fastembed"
MODEL = "BAAI/bge-small-zh-v1.5"


@lru_cache(maxsize=1)
def _load() -> tuple[object, np.ndarray, dict[str, int]] | None:
    if TextEmbedding is None:
        return None
    npy = EMBEDDING_DIR / "bge_small_zh.npy"
    keys_path = EMBEDDING_DIR / "keys.json"
    if not npy.exists() or not keys_path.exists():
        return None

    keys = json.loads(keys_path.read_text(encoding="utf-8"))
    matrix = np.load(npy).astype(np.float32)
    if matrix.shape[0] != len(keys["keys"]):
        return None

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    model = TextEmbedding(MODEL, cache_dir=str(CACHE_DIR))
    mapping = {key: index for index, key in enumerate(keys["keys"])}
    return model, matrix, mapping


class SemanticLawIndex:
    def __init__(self, articles: list[object]):
        self.available = False
        self.model = None
        self.matrix = None
        self.rows: list[int] = []

        loaded = _load()
        if loaded is None:
            return

        model, matrix, mapping = loaded
        rows: list[int] = []
        for article in articles:
            key = f"{article.law_id}:{article.article_no}"  # type: ignore[attr-defined]
            row = mapping.get(key)
            if row is None:
                return
            rows.append(row)

        self.model = model
        self.matrix = matrix
        self.rows = rows
        self.available = True

    def scores(self, text: str, doc_ids: list[int]) -> dict[int, float]:
        if not self.available or not doc_ids:
            return {}

        if hasattr(self.model, "query_embed"):
            vector = list(self.model.query_embed([text]))[0]
        else:  # pragma: no cover
            vector = list(self.model.embed([text]))[0]

        query = np.asarray(vector, dtype=np.float32)
        norm = float(np.linalg.norm(query))
        if norm == 0:
            return {}
        query /= norm

        rows = [self.rows[doc_id] for doc_id in doc_ids]
        sims = self.matrix[rows] @ query
        return {doc_id: float(score) for doc_id, score in zip(doc_ids, sims)}
