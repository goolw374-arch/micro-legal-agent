"""合同之外的证据：聊天承诺 vs 合同条款的冲突检测（v0.1）。

分工：
- LLM/VLM：把口语化的聊天截图抽成结构化的 Commitment（谁、什么时候、承诺了什么）。
- 这一层：确定性地比较「合同立场」和「聊天承诺」，给出红/黄/绿三色卡和建议。

为什么不让 LLM 直接判冲突：
- 同一份输入跑两次要能复现；
- 冲突分级规则要能单测；
- 答辩时能说清“哪一步是模型判断，哪一步是规则校验”。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

Level = Literal["red", "yellow", "green"]

TOPIC_LABEL = {"repair": "维修", "deposit": "押金", "rent": "租金"}

STANCE_LABEL = {
    "tenant_repairs": "租客负责维修",
    "landlord_repairs": "房东负责维修",
    "unclear": "合同未约定",
    "landlord_unilateral": "房东单方决定",
    "mutual": "双方协商",
    "return_30d": "30 日内退还",
    "return_7d": "7 日内退还",
    "return_on_checkout": "退租当天退还",
    "fixed": "租期内不涨",
    "negotiated": "续租协商",
}

# 逻辑上互斥的立场：同时出现就是“矛盾”，不是“差异”
INCOMPATIBLE: dict[str, list[frozenset[str]]] = {
    "repair": [frozenset({"tenant_repairs", "landlord_repairs"})],
    "deposit": [frozenset({"landlord_unilateral", "mutual"})],
    "rent": [
        frozenset({"landlord_unilateral", "fixed"}),
        frozenset({"landlord_unilateral", "negotiated"}),
    ],
}


@dataclass
class Commitment:
    topic: str
    speaker: str
    stance: str
    content: str
    timestamp: str = ""
    strength: str = "medium"
    gaps: tuple[str, ...] = field(default_factory=tuple)


@dataclass
class ContractPosition:
    topic: str
    stance: str
    clause_index: int | None = None
    severity: str = "medium"


@dataclass
class Conflict:
    topic: str
    level: Level
    title: str
    contract: ContractPosition
    commitment: Commitment
    suggestion: str

    def to_dict(self) -> dict:
        return {
            "topic": self.topic,
            "topic_label": TOPIC_LABEL.get(self.topic, self.topic),
            "level": self.level,
            "title": self.title,
            "contract": {
                "stance": self.contract.stance,
                "label": STANCE_LABEL.get(self.contract.stance, self.contract.stance),
                "clause_index": self.contract.clause_index,
                "severity": self.contract.severity,
            },
            "commitment": {
                "speaker": self.commitment.speaker,
                "stance": self.commitment.stance,
                "label": STANCE_LABEL.get(self.commitment.stance, self.commitment.stance),
                "content": self.commitment.content,
                "timestamp": self.commitment.timestamp,
                "strength": self.commitment.strength,
                "gaps": list(self.commitment.gaps),
            },
            "suggestion": self.suggestion,
        }


def positions_from_report(report: dict) -> dict[str, ContractPosition]:
    """从合同体检报告里提取三个主题的「合同立场」。

    这是原型做法：靠 finding 标题识别。
    正式版会让规则层直接输出 stance，不再解析标题。
    """
    positions: dict[str, ContractPosition] = {}

    for finding in report.get("findings", []):
        category = finding.get("category_id")
        title = finding.get("title", "")
        severity = finding.get("severity", "medium")
        clause = finding.get("clause_index")

        if category == "repair" and "转给租客" in title:
            positions["repair"] = ContractPosition("repair", "tenant_repairs", clause, severity)

        elif category == "deposit":
            match = re.search(r"（(\d+)天）", title)
            if match:
                days = int(match.group(1))
                stance = "return_30d" if days >= 15 else "return_7d"
                positions["deposit"] = ContractPosition("deposit", stance, clause, severity)

        elif category == "rent" and "单方调整租金" in title:
            positions["rent"] = ContractPosition("rent", "landlord_unilateral", clause, severity)

    return positions


def _level(contract: ContractPosition, commitment: Commitment) -> Level:
    if contract.stance == commitment.stance:
        return "green"
    pair = frozenset({contract.stance, commitment.stance})
    if pair in INCOMPATIBLE.get(contract.topic, []):
        return "red"
    return "yellow"


def _title(topic: str, level: Level) -> str:
    label = TOPIC_LABEL.get(topic, topic)
    if level == "red":
        return f"{label}：合同与聊天矛盾"
    if level == "yellow":
        return f"{label}：承诺只在聊天里"
    return f"{label}：合同与聊天一致"


def _evidence_note(commitment: Commitment) -> str:
    notes: list[str] = []
    gaps = " ".join(commitment.gaps)
    if "未实名" in gaps:
        notes.append("对方微信未实名，先用手机号/转账/视频确认身份")
    if "截图" in gaps:
        notes.append("只有截图不够，保留原始手机和完整对话")
    if commitment.strength == "weak":
        notes.append("目前证据强度偏弱")
    return "；".join(notes)


def _suggestion(contract: ContractPosition, commitment: Commitment, level: Level) -> str:
    contract_label = STANCE_LABEL.get(contract.stance, contract.stance)
    commitment_label = STANCE_LABEL.get(commitment.stance, commitment.stance)

    if level == "red":
        text = (
            f"合同写「{contract_label}」，聊天说「{commitment_label}」。"
            "口头承诺与书面条款冲突，签约后很难举证；建议今天补书面确认或补充协议。"
        )
    elif level == "yellow":
        text = (
            f"聊天承诺「{commitment_label}」没有写进合同；"
            "建议补进补充协议，或让对方在微信里再确认一次并保留原始记录。"
        )
    else:
        text = "合同与聊天一致，保留好原始记录即可。"

    note = _evidence_note(commitment)
    return f"{text} {note}".strip()


def detect_conflicts(
    positions: dict[str, ContractPosition],
    commitments: list[Commitment],
) -> list[Conflict]:
    conflicts: list[Conflict] = []
    for commitment in commitments:
        contract = positions.get(commitment.topic) or ContractPosition(
            topic=commitment.topic,
            stance="unclear",
        )
        level = _level(contract, commitment)
        conflicts.append(Conflict(
            topic=commitment.topic,
            level=level,
            title=_title(commitment.topic, level),
            contract=contract,
            commitment=commitment,
            suggestion=_suggestion(contract, commitment, level),
        ))
    return conflicts


def summary(conflicts: list[Conflict]) -> dict[str, int]:
    counts = {"red": 0, "yellow": 0, "green": 0}
    for conflict in conflicts:
        counts[conflict.level] += 1
    return counts
