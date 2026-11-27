"""用法（必须用 .venv-ocr 里的 Python，因为 fastembed 装在那里）：

    .\.venv-ocr\Scripts\python.exe scripts/build_law_vectors.py

输出：
    data/laws/embeddings/bge_small_zh.npy
    data/laws/embeddings/keys.json

BGE-small-zh-v1.5：512 维；用 hf-mirror 下载；缓存放项目内，避免 Temp 权限问题。
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

import numpy as np

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

ROOT = Path(__file__).resolve().parents[1]
LAW_FILES = [
    ROOT / "data/laws/national/civil_code.jsonl",
    ROOT / "data/laws/national/housing_rental_regulation_2025.jsonl",
    ROOT / "data/laws/interpretations/contract_general_2023.jsonl",
    ROOT / "data/laws/interpretations/lease_2020.jsonl",
    ROOT / "data/laws/local/beijing_rental_regulation.jsonl",
    ROOT / "data/laws/local/guangzhou_housing_rental_regulation.jsonl",
    ROOT / "data/laws/local/shanghai_rental_regulation.jsonl",
]
OUT_DIR = ROOT / "data/laws/embeddings"
CACHE_DIR = ROOT / "data/cache/fastembed"
MODEL = "BAAI/bge-small-zh-v1.5"


def load_articles() -> list[dict]:
    articles: list[dict] = []
    for path in LAW_FILES:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    articles.append(json.loads(line))
    return articles


def main() -> int:
    from fastembed import TextEmbedding

    articles = load_articles()
    if not articles:
        print("没有法条")
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    print(f"加载 {len(articles)} 条法条，模型 {MODEL} ...")
    model = TextEmbedding(MODEL, cache_dir=str(CACHE_DIR))
    vectors = list(model.embed([article["text"] for article in articles], batch_size=32))
    matrix = np.asarray(vectors, dtype=np.float32)

    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    matrix /= norms

    keys = [f"{article['law_id']}:{article['article_no']}" for article in articles]
    np.save(OUT_DIR / "bge_small_zh.npy", matrix)
    (OUT_DIR / "keys.json").write_text(
        json.dumps(
            {
                "model": MODEL,
                "dim": int(matrix.shape[1]),
                "count": int(matrix.shape[0]),
                "created_at": date.today().isoformat(),
                "keys": keys,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"写入 {matrix.shape} -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
