"""谈判话术生成。

输入是审查 finding，输出 3 条可直接发给房东/中介的消息：
friendly / firm / fallback。

边界：
- 只引用 finding 里的条款和法条；
- 不威胁、不教唆违法；
- 不暴露姓名/电话/身份证；
- 模型失败时回退到模板，不阻塞报告。
"""

from __future__ import annotations

import json

from ..llm.client import LLMClient
from ..llm.errors import LLMError

SYSTEM = """你是租客的谈判助手。根据给定的审查 finding，生成 3 条可直接发给房东/中介的消息。

要求：
1. friendly：先礼后兵，适合第一次沟通；
2. firm：明确底线，引用 finding 里的条款/法条；
3. fallback：对方拒绝时的退路（补充协议、留证据、换房）。
4. 每条不超过 120 字；
5. 只引用给定 finding 里出现过的条款/法条，不新增；
6. 不威胁、不辱骂、不教唆违法；
7. 每条提出一个具体可执行的修改；
8. 不暴露姓名、电话、身份证。

只输出 JSON：
{"messages":[{"tone":"friendly","text":"..."},{"tone":"firm","text":"..."},{"tone":"fallback","text":"..."}]}"""


def _compact(findings: list[dict], limit: int = 6) -> str:
    items = []
    for finding in findings[:limit]:
        items.append(
            {
                "title": finding.get("title", ""),
                "severity": finding.get("severity", ""),
                "advice": finding.get("advice", ""),
                "quote": finding.get("quote", "")[:160],
                "law_refs": finding.get("law_refs", []),
            }
        )
    return json.dumps(items, ensure_ascii=False, indent=2)


def fallback_messages(findings: list[dict]) -> list[dict]:
    top = findings[0] if findings else {}
    title = top.get("title") or "几处条款"
    advice = top.get("advice") or "双方书面确认修改内容。"
    law = (top.get("law_refs") or ["民法典"])[0]

    def trim(text: str) -> str:
        return text if len(text) <= 120 else text[:117] + "…"

    return [
        {
            "tone": "friendly",
            "text": trim(f"您好，我看了合同，有几处想和您确认：{title}。方便的话我们改一下，或者写进补充协议？"),
        },
        {
            "tone": "firm",
            "text": trim(f"根据{law}，{title}这条对我风险较大。我希望能改成：{advice}"),
        },
        {
            "tone": "fallback",
            "text": "如果这几处不能调整，我可能需要再考虑，或者把修改写成补充协议再签。",
        },
    ]


def generate_negotiation(
    findings: list[dict],
    client: LLMClient,
    goal: str = "让房东修改最关键的 2-3 条",
) -> dict:
    if not findings:
        return {"messages": fallback_messages([]), "model": "fallback"}

    user = f"""目标：{goal}

审查结果：
{_compact(findings)}

请输出 3 条消息。"""

    try:
        result = client.complete_json(system=SYSTEM, user=user)
    except LLMError:
        return {"messages": fallback_messages(findings), "model": "fallback"}

    raw = result.data.get("messages")
    if not isinstance(raw, list) or len(raw) < 3:
        return {"messages": fallback_messages(findings), "model": "fallback"}

    messages: list[dict] = []
    for index, item in enumerate(raw[:3]):
        if not isinstance(item, dict):
            continue
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        messages.append({"tone": item.get("tone") or ["friendly", "firm", "fallback"][index], "text": text.strip()})

    if len(messages) < 3:
        return {"messages": fallback_messages(findings), "model": "fallback"}

    return {"messages": messages, "model": result.model}


__all__ = ["generate_negotiation", "fallback_messages"]
