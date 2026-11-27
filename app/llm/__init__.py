"""LLM 客户端：OpenAI 兼容协议、JSON 输出、重试、可注入 transport。"""

from .client import LLMClient, LLMResult
from .config import LLMConfig
from .errors import LLMConfigError, LLMError, LLMResponseError

__all__ = [
    "LLMClient",
    "LLMResult",
    "LLMConfig",
    "LLMError",
    "LLMConfigError",
    "LLMResponseError",
]
