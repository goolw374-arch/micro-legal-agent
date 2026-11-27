"""审查链路的文本工具：归一化、中文数字、轻量分词。

不引入 jieba：合同/法条是短文本，中文二元组 + 英文/数字整词足够做 BM25 召回。
"""

from __future__ import annotations

import re

_CN_DIGITS = {
    "零": 0,
    "〇": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000}

_PUNCT_RE = re.compile(
    r"[\s，。；：、！？·“”‘’（）()\[\]【】《》<>/\\|,.;:!?\-—_]+"
)
_RUN_RE = re.compile(r"[\u4e00-\u9fff]+|[A-Za-z0-9]+")


def cn_to_int(raw: str) -> int:
    """把「七百一十二」「712」转成 int；无法解析返回 0。"""
    raw = raw.strip()
    if raw.isdigit():
        return int(raw)

    total = 0
    section = 0
    number = 0
    for char in raw:
        if char in _CN_DIGITS:
            number = _CN_DIGITS[char]
        elif char in _CN_UNITS:
            unit = _CN_UNITS[char]
            if number == 0:
                number = 1
            section += number * unit
            number = 0
        else:
            return 0
    return section + number


def normalize(text: str) -> str:
    """去掉空白和标点，只留汉字/字母/数字，用于原文子串核对。"""
    return _PUNCT_RE.sub("", text or "")


def tokenize(text: str) -> list[str]:
    """中文二元组 + 英文/数字整词。"""
    tokens: list[str] = []
    for run in _RUN_RE.findall(text or ""):
        if "\u4e00" <= run[0] <= "\u9fff":
            if len(run) == 1:
                tokens.append(run)
            else:
                tokens.extend(run[i : i + 2] for i in range(len(run) - 1))
        else:
            tokens.append(run.lower())
    return tokens


def snippet(text: str, limit: int = 160) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit] + "…"
