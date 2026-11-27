"""把民法典「租赁合同」章从官方转载页面抽成结构化语料。

输入：人民政协网转载的新华社受权发布版 HTML。
输出：data/laws/national/civil_code_lease.jsonl

注意：
- 这只是 v0 种子，`needs_review=true`；
- 正式上线前要与国家法律法规数据库（flk.npc.gov.cn）逐条比对；
- 脚本不抓取、不推断，只做 HTML → 文本 → 条文的确定性转换。
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

DIGITS = {
    "零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}

ARTICLE_RE = re.compile(r"(?m)^\s*第([零〇一二三四五六七八九十百]+)条")


def cn_to_int(raw: str) -> int:
    total = 0
    rest = raw

    if "百" in rest:
        left, _, rest = rest.partition("百")
        total += (DIGITS.get(left, 1) if left else 1) * 100

    if "十" in rest:
        left, _, rest = rest.partition("十")
        total += (DIGITS.get(left, 1) if left else 1) * 10

    rest = rest.lstrip("零〇")
    if rest:
        total += DIGITS.get(rest[0], 0)

    return total


def html_to_text(raw_html: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?</\1>", "", raw_html)
    text = re.sub(r"(?i)</p\s*>", "\n", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?s)<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def extract_articles(text: str, start_label: str, end_label: str) -> list[dict]:
    start = text.find(start_label)
    end = text.find(end_label)
    if start < 0 or end < 0 or end <= start:
        raise ValueError("找不到章节起止标记，检查 HTML 是否为预期页面")

    section = text[start:end]
    matches = list(ARTICLE_RE.finditer(section))
    if not matches:
        raise ValueError("章节内没有找到条文")

    articles: list[dict] = []
    for index, match in enumerate(matches):
        body_start = match.end()
        body_end = matches[index + 1].start() if index + 1 < len(matches) else len(section)
        body = section[body_start:body_end].strip()
        body = re.sub(r"\n\s*\n+", "\n", body).strip()
        if len(body) < 5:
            continue

        articles.append({
            "law_id": "civil_code",
            "law_title": "中华人民共和国民法典",
            "article_no": cn_to_int(match.group(1)),
            "article_label": match.group(0),
            "chapter": "第十四章 租赁合同",
            "text": body,
            "text_hash": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "version": "2020-05-28",
            "effective_from": "2021-01-01",
            "effective_to": None,
            "city": "全国",
            "source_url": "https://www.rmzxw.com.cn/c/2020-06-01/2587006_22.shtml",
            "source_type": "official_media_xinhua",
            "retrieved_at": "2026-11-25",
            "status": "active",
            "needs_review": True,
        })

    return articles


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    raw = args.html.read_bytes()
    for encoding in ("utf-8", "gb18030"):
        try:
            raw_html = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SystemExit("无法解码 HTML")

    text = html_to_text(raw_html)
    end_label = "第七百三十五条"
    if end_label not in text:
        # 人民政协网这一页只到 734 条，735 条在下一页；用编辑署名作为截断
        end_label = "编辑："
    articles = extract_articles(text, "第七百零三条", end_label)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for article in articles:
            handle.write(json.dumps(article, ensure_ascii=False) + "\n")

    print(f"wrote {len(articles)} articles -> {args.out}")
    print(f"first={articles[0]['article_label']} last={articles[-1]['article_label']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
