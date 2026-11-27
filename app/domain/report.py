"""报告模型与评分。

评分只做「风险相对分」，不是法律意见，也不是房屋价值评估。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .taxonomy import (
    CATEGORY_BY_ID,
    SEVERITY_LABEL,
    SEVERITY_ORDER,
    SEVERITY_WEIGHT,
    Severity,
)


@dataclass
class Finding:
    category_id: str
    kind: str  # missing | risky | note
    severity: Severity
    title: str
    quote: str = ""
    clause_index: int | None = None
    reason: str = ""
    advice: str = ""
    law_refs: tuple[str, ...] = ()

    @property
    def category_name(self) -> str:
        category = CATEGORY_BY_ID.get(self.category_id)
        return category.name if category else self.category_id

    def to_dict(self) -> dict:
        return {
            "category_id": self.category_id,
            "category_name": self.category_name,
            "kind": self.kind,
            "severity": self.severity,
            "severity_label": SEVERITY_LABEL[self.severity],
            "title": self.title,
            "quote": self.quote,
            "clause_index": self.clause_index,
            "reason": self.reason,
            "advice": self.advice,
            "law_refs": list(self.law_refs),
        }


@dataclass
class Report:
    score: int
    grade: str
    counts: dict[str, int]
    facts: dict[str, str]
    findings: list[Finding] = field(default_factory=list)

    @property
    def top_actions(self) -> list[str]:
        actions: list[str] = []
        for finding in self.findings:
            if finding.severity != "high" or not finding.advice:
                continue
            if finding.advice in actions:
                continue
            actions.append(finding.advice)
            if len(actions) == 3:
                break
        return actions

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "grade": self.grade,
            "counts": self.counts,
            "facts": self.facts,
            "top_actions": self.top_actions,
            "findings": [f.to_dict() for f in self.findings],
        }


def _grade(score: int) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 55:
        return "C"
    return "D"


def build_report(findings: list[Finding], facts: dict[str, str]) -> Report:
    findings = sorted(
        findings,
        key=lambda f: (
            SEVERITY_ORDER[f.severity],
            f.clause_index if f.clause_index is not None else 999,
            f.title,
        ),
    )

    counts = {"high": 0, "medium": 0, "low": 0}
    for finding in findings:
        counts[finding.severity] += 1

    deduction = sum(SEVERITY_WEIGHT[f.severity] for f in findings)
    score = max(10, min(100, round(100 - deduction)))

    return Report(
        score=score,
        grade=_grade(score),
        counts=counts,
        facts=facts,
        findings=findings,
    )
