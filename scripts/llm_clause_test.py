"""真实 LLM 条款审查冒烟测试。

用法：
    python scripts/llm_clause_test.py

只测一件事：给一条真实条款 + 一条法条，模型能不能输出结构化、可用的风险判断。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.llm import LLMClient, LLMConfig, LLMConfigError, LLMError  # noqa: E402

SYSTEM = """你是房屋租赁合同审查助手。只输出一个 JSON 对象，不要 Markdown，不要解释。
JSON 字段：
- risk: 一句话风险标题
- severity: "high" | "medium" | "low"
- explanation: 2-3 句解释，必须引用给定法条
- advice: 一句可执行的谈判/修改建议
- law_refs: 字符串数组，只写给定法条的简称，如 "民法典第712条"
"""

CLAUSE = """2、乙方应合理使用其所承租的房屋及其附属设施。如乙方因使用不当造成房屋及设施损坏的，
尤其是冰箱、洗衣机、热水器、空调等重要家电，乙方自费负责维修。"""

LAW = """《中华人民共和国民法典》第七百一十二条：出租人应当履行租赁物的维修义务，
但是当事人另有约定的除外。"""

USER = f"""条款：
{CLAUSE}

法条：
{LAW}

问题：这条对租客有什么风险？自然老化/设备老化是否被覆盖？给出可执行的谈判建议。"""


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    try:
        client = LLMClient(LLMConfig.from_env())
        result = client.complete_json(system=SYSTEM, user=USER)
    except LLMConfigError as exc:
        print(f"配置缺失：{exc}", file=sys.stderr)
        return 2
    except LLMError as exc:
        print(f"调用失败：{exc}", file=sys.stderr)
        return 1

    print(json.dumps(result.data, ensure_ascii=False, indent=2))
    print(
        f"model={result.model}｜prompt={result.prompt_tokens}｜"
        f"completion={result.completion_tokens}｜latency={result.latency_ms:.0f}ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
