"""从官方网页导入一部法规/司法解释为 JSONL。

用法：
    python scripts/import_law_page.py \
      --url https://... \
      --law-id beijing_rental_regulation \
      --title 北京市住房租赁条例 \
      --city 北京 \
      --version 2022-05-25 \
      --effective-from 2022-09-01 \
      --source-type local_regulation \
      --out data/laws/local/beijing_rental_regulation.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ARTICLE_RE = re.compile(r"(?m)^\s*(第[零〇一二三四五六七八九十百千]+条)\s*")
CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNITS = {"十": 10, "百": 100, "千": 1000}


def cn_to_int(raw: str) -> int:
    raw = raw.strip()
    if raw.isdigit():
        return int(raw)
    total = section = number = 0
    for char in raw:
        if char in CN_DIGITS:
            number = CN_DIGITS[char]
        elif char in CN_UNITS:
            unit = CN_UNITS[char]
            if number == 0:
                number = 1
            section += number * unit
            number = 0
        else:
            return 0
    return section + number


def extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript"]):
        tag.decompose()

    # 政府页面有的条文不在 <p> 里，直接用全文更稳；条文前的导航会在 split 时被忽略
    text = soup.get_text("\n", strip=True)

    text = text.replace("\u3000", " ").replace("\xa0", " ")
    # 有的页面把“第六条”拆成“第\n六条”
    text = re.sub(
        r"(?m)^第\s*\n\s*([零〇一二三四五六七八九十百千]+)\s*\n?\s*条",
        r"第\1条",
        text,
    )
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_articles(text: str) -> list[dict]:
    parts = ARTICLE_RE.split(text)
    articles: list[dict] = []

    # re.split 后：["前言", "第一条", "正文", "第二条", "正文", ...]
    for index in range(1, len(parts) - 1, 2):
        label = parts[index].strip()
        body = parts[index + 1].strip()
        body = re.split(r"\n第[零〇一二三四五六七八九十百千]+章", body)[0].strip()
        if len(body) < 8:
            continue
        no = cn_to_int(label[1:-1])
        if no <= 0:
            continue
        articles.append({"article_no": no, "article_label": label, "text": body})

    # 去重（同一部法规里条文号唯一）
    seen: set[int] = set()
    unique: list[dict] = []
    for article in articles:
        if article["article_no"] in seen:
            continue
        seen.add(article["article_no"])
        unique.append(article)
    return unique


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--law-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--city", default="全国")
    parser.add_argument("--version", required=True)
    parser.add_argument("--effective-from", required=True)
    parser.add_argument("--source-type", default="official_web")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    response = requests.get(args.url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    response.encoding = response.apparent_encoding or "utf-8"

    text = extract_text(response.text)
    articles = parse_articles(text)
    if len(articles) < 3:
        print(f"只解析到 {len(articles)} 条，检查页面结构。", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for article in articles:
            record = {
                "law_id": args.law_id,
                "law_title": args.title,
                "article_no": article["article_no"],
                "article_label": article["article_label"],
                "chapter": "",
                "text": article["text"],
                "text_hash": hashlib.sha256(article["text"].encode("utf-8")).hexdigest(),
                "version": args.version,
                "effective_from": args.effective_from,
                "effective_to": None,
                "city": args.city,
                "source_url": args.url,
                "source_type": args.source_type,
                "retrieved_at": date.today().isoformat(),
                "status": "active",
                "needs_review": True,
            }
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"写入 {len(articles)} 条 -> {args.out}")
    for article in articles[:3]:
        print(f"  {article['article_label']} {article['text'][:40]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
