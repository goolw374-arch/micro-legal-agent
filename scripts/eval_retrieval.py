"""检索评测：recall@4。

用法：
    python scripts/eval_retrieval.py
    python scripts/eval_retrieval.py --top-k 6 --vector
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.rag.loader import load_law_articles
from app.review.verifier import LawIndex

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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument("--vector", action="store_true")
    args = parser.parse_args()

    articles = []
    for path in LAW_FILES:
        if path.exists():
            articles.extend(load_law_articles(path))
    index = LawIndex(articles)

    queries = json.loads((ROOT / "data/eval/retrieval_queries.json").read_text(encoding="utf-8"))
    total_expected = 0
    total_hit = 0
    full_hit = 0

    print(f"法条 {len(articles)}｜queries {len(queries)}｜top_k {args.top_k}｜vector {args.vector}")
    print("-" * 72)
    for item in queries:
        expected = item["expected"]
        category = item.get("category")
        if category:
            hits = index.search_with_hints(
                item["query"], [category], top_k=args.top_k, use_vector=args.vector
            )
        else:
            hits = index.search(item["query"], top_k=args.top_k, use_vector=args.vector)
        hit_keys = {f"{article.law_id}:{article.article_no}" for article in hits}
        matched = [key for key in expected if key in hit_keys]
        total_expected += len(expected)
        total_hit += len(matched)
        if len(matched) == len(expected):
            full_hit += 1
        status = "OK" if len(matched) == len(expected) else "MISS"
        print(f"{status:4} {item['id']:24} {len(matched)}/{len(expected)}")
        if len(matched) < len(expected):
            print("      query:", item["query"])
            print("      hit  :", [f"{a.citation}" for a in hits])
            print("      miss :", [key for key in expected if key not in hit_keys])

    recall = total_hit / total_expected if total_expected else 0
    full_rate = full_hit / len(queries) if queries else 0
    print("-" * 72)
    print(f"recall@{args.top_k} = {total_hit}/{total_expected} = {recall:.1%}")
    print(f"full-hit queries = {full_hit}/{len(queries)} = {full_rate:.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
