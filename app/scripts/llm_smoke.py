"""DeepSeek 连通性冒烟测试。

用法：
    python -m app.scripts.llm_smoke --mock   # 不联网，验证解析/重试链路
    python -m app.scripts.llm_smoke          # 真实调用，需要 .env 里的 LLM_API_KEY
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.llm import LLMClient, LLMConfig, LLMConfigError, LLMError  # noqa: E402

SYSTEM = "你是严格的 JSON 生成器，只输出一个 JSON 对象，不要 Markdown，不要解释。"
USER = '请输出 JSON：{"ok": true, "provider": "deepseek", "purpose": "smoke test"}'


def _mock_transport(url: str, headers: dict, payload: dict, timeout: float) -> dict:
    return {
        "model": "mock-deepseek",
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {"ok": True, "provider": "mock", "purpose": "smoke test"},
                        ensure_ascii=False,
                    )
                }
            }
        ],
        "usage": {"prompt_tokens": 42, "completion_tokens": 12},
    }


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="DeepSeek 连通性测试")
    parser.add_argument("--mock", action="store_true", help="不联网，用假响应验证链路")
    args = parser.parse_args()

    if args.mock:
        config = LLMConfig(
            base_url="mock://local",
            api_key="mock",
            model="mock-deepseek",
            retry_backoff=0,
        )
        client = LLMClient(config, transport=_mock_transport)
    else:
        config = LLMConfig.from_env()
        client = LLMClient(config)

    try:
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
        f"completion={result.completion_tokens}｜"
        f"latency={result.latency_ms:.0f}ms｜attempts={result.attempts}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
