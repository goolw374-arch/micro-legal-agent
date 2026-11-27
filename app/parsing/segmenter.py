"""把合同正文切成「条」。

真实合同有三种常见形态：
1. 第X条 + 内容（标准合同）
2. 一、二、三 + 内容（简易合同）
3. 完全没有编号，几段话写完（手写/聊天记录）

这里先做 1/2 的确定性切分，形态 3 走段落兜底。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# 行首编号：第X条 / 一、 / 1. / （一）
TOP_HEADING_RE = re.compile(
    r"^\s*(?:"
    r"第[一二三四五六七八九十百零〇\d]+条"
    r"|[一二三四五六七八九十]+、"
    r")"
)
SUB_HEADING_RE = re.compile(
    r"^\s*(?:"
    r"\d{1,2}[.、．]"
    r"|[（(][一二三四五六七八九十]+[)）]"
    r")"
)
HEADING_RE = re.compile(f"(?:{TOP_HEADING_RE.pattern}|{SUB_HEADING_RE.pattern})")

# 兜底切分：按中文句号断句，再按长度聚合
SENTENCE_RE = re.compile(r"[^。！？；\n]+[。！？；]?")


@dataclass
class Clause:
    index: int
    heading: str
    text: str

    @property
    def char_count(self) -> int:
        """正文字数（不含空白）。用属性而不是缓存，避免追加内容后统计失真。"""
        return len(re.sub(r"\s+", "", self.text))

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "heading": self.heading,
            "text": self.text,
            "char_count": self.char_count,
        }


def _clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u3000]+", " ", text)
    return text.strip()


def _fallback_split(text: str, chunk_chars: int = 320) -> list[Clause]:
    """没有编号时，按句号聚合成长度相近的段落。"""
    sentences = [s.strip() for s in SENTENCE_RE.findall(text) if s.strip()]
    if not sentences:
        return []

    chunks: list[str] = []
    buf = ""
    for sentence in sentences:
        if buf and len(buf) + len(sentence) > chunk_chars:
            chunks.append(buf)
            buf = sentence
        else:
            buf += sentence
    if buf:
        chunks.append(buf)

    return [
        Clause(index=i + 1, heading=f"第{i + 1}段", text=chunk)
        for i, chunk in enumerate(chunks)
    ]


def split_clauses(text: str) -> list[Clause]:
    """优先按编号切；编号少于 3 条时退回段落切分。

    有顶层编号（第X条 / 一、）时，把 1、/（一）这类子项归入父节，
    避免把“二、租赁期限”和它的 1、2、3 拆成一堆没有上下文的碎片。
    """
    text = _clean(text)
    lines = [line.strip() for line in text.split("\n")]
    has_top = any(TOP_HEADING_RE.match(line) for line in lines if line)
    has_any_heading = any(
        TOP_HEADING_RE.match(line) or SUB_HEADING_RE.match(line)
        for line in lines
        if line
    )

    clauses: list[Clause] = []
    current: Clause | None = None

    for line in lines:
        if not line:
            continue

        is_top = bool(TOP_HEADING_RE.match(line))
        is_sub = bool(SUB_HEADING_RE.match(line))

        # 顶层标题；或整份合同没有顶层编号时，把 1、当作顶层
        if is_top or (is_sub and not has_top):
            if current is not None:
                clauses.append(current)
            current = Clause(index=len(clauses) + 1, heading=line[:48], text=line)
            continue

        # 有顶层编号时，子项并入父节
        if is_sub and has_top and current is None:
            current = Clause(index=1, heading=line[:48], text=line)
            continue

        if current is None:
            current = Clause(index=1, heading="前言", text=line)
        else:
            current.text = f"{current.text}\n{line}"

    if current is not None:
        clauses.append(current)

    # 完全没有编号，才走段落兜底；有编号但只有 1–2 条，保留编号切分
    if len(clauses) < 3 and not has_any_heading:
        fallback = _fallback_split(text)
        if fallback:
            return fallback

    # 去掉只有标题、没有实质内容的空条
    substantive = [c for c in clauses if c.char_count >= 8]
    result = substantive or clauses

    # 重新编号：合同首部（标题、甲乙双方）记为 0，正文从第一条开始
    for position, clause in enumerate(result, start=1):
        clause.index = position
    if result and result[0].heading == "前言":
        result[0].index = 0
        for position, clause in enumerate(result[1:], start=1):
            clause.index = position

    return result
