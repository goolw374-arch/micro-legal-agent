"""极简 OpenAI 兼容客户端。

为什么不用 openai SDK：
- 项目主体是零依赖的，多一个 SDK 就多一层安装/版本问题；
- 我们只需要一个 POST 和 JSON 解析，stdlib 足够；
- transport 可注入，测试不需要联网。

DeepSeek 的兼容端点是 `{base_url}/chat/completions`，所以 base_url 默认带 `/v1`。
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable

from .config import LLMConfig
from .errors import LLMConfigError, LLMError, LLMResponseError

Transport = Callable[[str, dict, dict, float], dict]


@dataclass
class LLMResult:
    data: dict
    text: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    attempts: int


def _http_post(url: str, headers: dict, payload: dict, timeout: float) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _read_http_error(exc: urllib.error.HTTPError) -> str:
    try:
        body = exc.read().decode("utf-8", errors="ignore")
        return (body or str(exc.reason))[:500]
    except Exception:  # pragma: no cover - 只在异常路径里
        return str(exc.reason)


class LLMClient:
    def __init__(self, config: LLMConfig, transport: Transport | None = None):
        self.config = config
        self._transport = transport or _http_post

    def complete_json(self, system: str, user: str) -> LLMResult:
        """要求模型输出 JSON 对象，并解析成 dict。

        约定：system/user 里必须出现 "json" 字样，否则部分网关会拒绝 JSON 模式。
        """
        self.config.require_key()

        url = f"{self.config.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.config.temperature,
            "response_format": {"type": "json_object"},
            "stream": False,
        }

        last_error: LLMError | None = None

        for attempt in range(1, self.config.max_retries + 2):
            started = time.perf_counter()
            try:
                response = self._transport(url, headers, payload, self.config.timeout)
                latency_ms = (time.perf_counter() - started) * 1000

                text = response["choices"][0]["message"]["content"]
                data = json.loads(text)
                if not isinstance(data, dict):
                    raise LLMResponseError("模型返回的 JSON 顶层不是对象")

                usage = response.get("usage") or {}
                return LLMResult(
                    data=data,
                    text=text,
                    model=response.get("model", self.config.model),
                    prompt_tokens=int(usage.get("prompt_tokens", 0)),
                    completion_tokens=int(usage.get("completion_tokens", 0)),
                    latency_ms=latency_ms,
                    attempts=attempt,
                )

            except urllib.error.HTTPError as exc:
                last_error = LLMError(f"HTTP {exc.code}: {_read_http_error(exc)}")
                # 4xx 里只有 429 值得重试；401/403 是 Key 问题，重试没用
                if exc.code in (400, 401, 403, 404):
                    raise last_error from exc
                if attempt > self.config.max_retries:
                    raise last_error from exc

            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = LLMError(f"网络错误：{exc}")
                if attempt > self.config.max_retries:
                    raise last_error from exc

            except json.JSONDecodeError as exc:
                raise LLMResponseError("模型返回的不是合法 JSON") from exc

            except (KeyError, IndexError, TypeError) as exc:
                raise LLMResponseError(f"响应结构异常：{exc}") from exc

            time.sleep(self.config.retry_backoff * (2 ** (attempt - 1)))

        raise last_error or LLMError("未知错误")


__all__ = ["LLMClient", "LLMResult", "Transport", "LLMConfigError"]
