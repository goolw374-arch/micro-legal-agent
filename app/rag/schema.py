"""法规条文的数据模型。

一条记录 = 一部法规的一个版本的一条条文。
`effective_from/effective_to` 是版本的核心：合同签订日决定适用哪一版。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class LawArticle:
    law_id: str
    law_title: str
    article_no: int
    article_label: str
    chapter: str
    text: str
    version: str
    effective_from: date
    effective_to: date | None
    city: str
    source_url: str
    source_type: str
    retrieved_at: str
    status: str
    needs_review: bool
    text_hash: str

    @classmethod
    def from_dict(cls, data: dict) -> "LawArticle":
        effective_to = data.get("effective_to")
        return cls(
            law_id=data["law_id"],
            law_title=data["law_title"],
            article_no=int(data["article_no"]),
            article_label=data["article_label"],
            chapter=data.get("chapter", ""),
            text=data["text"],
            version=data["version"],
            effective_from=date.fromisoformat(data["effective_from"]),
            effective_to=date.fromisoformat(effective_to) if effective_to else None,
            city=data.get("city", "全国"),
            source_url=data["source_url"],
            source_type=data.get("source_type", "unknown"),
            retrieved_at=data.get("retrieved_at", ""),
            status=data.get("status", "active"),
            needs_review=bool(data.get("needs_review", True)),
            text_hash=data.get("text_hash", ""),
        )

    @property
    def citation(self) -> str:
        return f"《{self.law_title}》{self.article_label}（{self.version}）"
