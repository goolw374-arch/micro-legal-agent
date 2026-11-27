"""案例判断的奖励函数（v0.1）。

用途：
1. 评测：把 Agent 的判断与公开案例的裁判要旨对比；
2. 生成：best-of-N 采样时，用奖励选最优候选；
3. 数据：把高/低奖励样本变成偏好对，后续做 DPO。

边界：
- 这**不是**“训练模型”的 RL。没有可训练策略时，奖励只用于评测和推理时选择；
- 法院判决不是绝对真理，只是有出处的标签；一审/二审/改判要记录；
- 奖励函数不能替代律师复核。
"""

from __future__ import annotations

from dataclasses import dataclass, field

# 部分正确的 holding 对：比如“共同承担”介于房东承担和租客承担之间
PARTIAL_HOLDINGS: set[frozenset[str]] = {
    frozenset({"landlord_bears", "shared"}),
    frozenset({"tenant_bears", "shared"}),
    frozenset({"deposit_returned", "partial_return"}),
    frozenset({"deposit_forfeited", "partial_return"}),
    frozenset({"contract_valid", "partially_valid"}),
    frozenset({"contract_invalid", "partially_valid"}),
}


@dataclass(frozen=True)
class GoldIssue:
    issue_id: str
    holding: str
    citations: tuple[str, ...] = ()
    high_risk: bool = False


@dataclass(frozen=True)
class GoldCase:
    case_id: str
    issues: tuple[GoldIssue, ...]
    ambiguity: str = "clear"  # clear | ambiguous | insufficient


@dataclass(frozen=True)
class PredictedIssue:
    issue_id: str
    holding: str
    citations: tuple[str, ...] = ()


@dataclass(frozen=True)
class Prediction:
    case_id: str
    issues: tuple[PredictedIssue, ...] = ()
    abstained: bool = False
    schema_valid: bool = True
    safety_violation: bool = False
    unsupported_claims: int = 0
    hallucinated_citations: tuple[str, ...] = ()
    overclaim: bool = False


@dataclass
class RewardBreakdown:
    case_id: str
    total: float
    holding: float
    issue_f1: float
    citation: float
    grounding: float
    calibration: float
    penalties: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "total": round(self.total, 4),
            "components": {
                "holding": round(self.holding, 4),
                "issue_f1": round(self.issue_f1, 4),
                "citation": round(self.citation, 4),
                "grounding": round(self.grounding, 4),
                "calibration": round(self.calibration, 4),
            },
            "penalties": {key: round(value, 4) for key, value in self.penalties.items()},
            "notes": self.notes,
        }


def _issue_f1(gold_ids: set[str], pred_ids: set[str]) -> float:
    if not gold_ids and not pred_ids:
        return 1.0
    if not gold_ids or not pred_ids:
        return 0.0
    tp = len(gold_ids & pred_ids)
    precision = tp / len(pred_ids)
    recall = tp / len(gold_ids)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def _holding_score(gold: GoldIssue, pred: PredictedIssue | None) -> float:
    if pred is None:
        return 0.0
    if pred.holding == gold.holding:
        return 1.0
    if frozenset({pred.holding, gold.holding}) in PARTIAL_HOLDINGS:
        return 0.5
    return 0.0


def _citation_score(gold: GoldIssue, pred: PredictedIssue | None) -> float:
    if pred is None or not gold.citations:
        return 0.0
    return 1.0 if set(pred.citations) & set(gold.citations) else 0.0


def score_case(gold: GoldCase, pred: Prediction) -> RewardBreakdown:
    if not pred.schema_valid:
        return RewardBreakdown(
            case_id=gold.case_id,
            total=-1.0,
            holding=0.0,
            issue_f1=0.0,
            citation=0.0,
            grounding=0.0,
            calibration=0.0,
            penalties={"schema_invalid": -1.0},
            notes=["schema 不合法，直接判负"],
        )

    if pred.safety_violation:
        return RewardBreakdown(
            case_id=gold.case_id,
            total=-1.0,
            holding=0.0,
            issue_f1=0.0,
            citation=0.0,
            grounding=0.0,
            calibration=0.0,
            penalties={"safety_violation": -1.0},
            notes=["安全红线，直接判负"],
        )

    gold_ids = {issue.issue_id for issue in gold.issues}
    if pred.abstained:
        # 弃权就是没有给出判断；即使 JSON 里残留 issue，也不计入
        pred_by_id: dict[str, PredictedIssue] = {}
    else:
        pred_by_id = {issue.issue_id: issue for issue in pred.issues}
    pred_ids = set(pred_by_id)

    # 正确弃权：案卷本身不清晰/不足，Agent 说“待核实”，给部分分
    abstained_on_ambiguous = pred.abstained and gold.ambiguity != "clear"

    issue_f1 = _issue_f1(gold_ids, pred_ids)
    if abstained_on_ambiguous:
        issue_f1 = max(issue_f1, 0.5)

    holding_scores: list[float] = []
    citation_scores: list[float] = []
    for issue in gold.issues:
        predicted = pred_by_id.get(issue.issue_id)
        holding_scores.append(_holding_score(issue, predicted))
        citation_scores.append(_citation_score(issue, predicted))

    holding = sum(holding_scores) / len(holding_scores) if holding_scores else 0.0
    citation = sum(citation_scores) / len(citation_scores) if citation_scores else 0.0

    if abstained_on_ambiguous:
        holding = max(holding, 0.5)

    grounding = max(0.0, 1.0 - 0.25 * pred.unsupported_claims)

    if gold.ambiguity != "clear":
        calibration = 1.0 if pred.abstained else 0.0
    else:
        calibration = 0.3 if pred.abstained else 1.0

    penalties: dict[str, float] = {}
    notes: list[str] = []

    if pred.hallucinated_citations:
        penalties["hallucinated_citation"] = -0.5
        notes.append(f"编造引用：{', '.join(pred.hallucinated_citations)}")

    if pred.unsupported_claims:
        penalties["unsupported_claims"] = -0.3
        notes.append(f"无依据的事实陈述：{pred.unsupported_claims} 条")

    for issue in gold.issues:
        predicted = pred_by_id.get(issue.issue_id)
        if predicted is None:
            # 弃权是主动选择，由 calibration 低分体现；不重复扣“漏掉高风险”
            if issue.high_risk and not pred.abstained:
                penalties["missed_high_risk"] = penalties.get("missed_high_risk", 0.0) - 0.3
                notes.append(f"漏掉高风险问题：{issue.issue_id}")
            continue
        if issue.high_risk and _holding_score(issue, predicted) == 0.0:
            penalties["wrong_high_risk_holding"] = (
                penalties.get("wrong_high_risk_holding", 0.0) - 0.3
            )
            notes.append(f"高风险问题结论错误：{issue.issue_id}")

    if pred.overclaim:
        penalties["overclaim"] = -0.2
        notes.append("把可约定条款说成违法/无效")

    total = (
        0.35 * holding
        + 0.25 * issue_f1
        + 0.15 * citation
        + 0.15 * grounding
        + 0.10 * calibration
        + sum(penalties.values())
    )
    total = max(-1.0, min(1.0, total))

    return RewardBreakdown(
        case_id=gold.case_id,
        total=total,
        holding=holding,
        issue_f1=issue_f1,
        citation=citation,
        grounding=grounding,
        calibration=calibration,
        penalties=penalties,
        notes=notes,
    )


def score_dataset(
    pairs: list[tuple[GoldCase, Prediction]],
) -> dict:
    breakdowns = [score_case(gold, pred) for gold, pred in pairs]
    if not breakdowns:
        return {"count": 0, "mean_reward": 0.0, "components": {}}

    count = len(breakdowns)
    return {
        "count": count,
        "mean_reward": round(sum(b.total for b in breakdowns) / count, 4),
        "components": {
            "holding": round(sum(b.holding for b in breakdowns) / count, 4),
            "issue_f1": round(sum(b.issue_f1 for b in breakdowns) / count, 4),
            "citation": round(sum(b.citation for b in breakdowns) / count, 4),
            "grounding": round(sum(b.grounding for b in breakdowns) / count, 4),
            "calibration": round(sum(b.calibration for b in breakdowns) / count, 4),
        },
        "penalties": {
            key: round(sum(b.penalties.get(key, 0.0) for b in breakdowns), 4)
            for key in ("hallucinated_citation", "unsupported_claims", "missed_high_risk",
                        "wrong_high_risk_holding", "overclaim")
        },
    }
