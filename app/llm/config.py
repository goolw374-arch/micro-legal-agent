"""配置：从环境变量 / .env 读取。

不引入 python-dotenv，保持零依赖；.env 只做最简单的 KEY=VALUE 解析。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .errors import LLMConfigError


def load_dotenv(path: str | Path = ".env") -> None:
    """把 .env 读进 os.environ；已存在的环境变量不覆盖。"""
    env_path = Path(path)
    if not env_path.exists():
        return

    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class LLMConfig:
    base_url: str = "https://api.deepseek.com/v1"
    api_key: str = ""
    model: str = "deepseek-chat"
    temperature: float = 0.0
    timeout: float = 60.0
    max_retries: int = 2
    retry_backoff: float = 1.0

    @classmethod
    def from_env(cls) -> "LLMConfig":
        load_dotenv()
        return cls(
            base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/"),
            api_key=os.getenv("LLM_API_KEY", "").strip(),
            model=os.getenv("LLM_MODEL", "deepseek-chat").strip(),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
            timeout=float(os.getenv("LLM_TIMEOUT", "60")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
            retry_backoff=float(os.getenv("LLM_RETRY_BACKOFF", "1.0")),
        )

    def require_key(self) -> None:
        if not self.api_key:
            raise LLMConfigError(
                "未配置 LLM_API_KEY。把 .env.example 复制为 .env，填入 DeepSeek 的 Key；"
                "也可以先跑 `python -m app.scripts.llm_smoke --mock` 验证链路。"
            )
