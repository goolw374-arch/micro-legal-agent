"""LLM 错误类型。"""


class LLMError(Exception):
    """调用失败（网络、HTTP、重试耗尽）。"""


class LLMConfigError(LLMError):
    """配置缺失或非法（例如没有 API Key）。"""


class LLMResponseError(LLMError):
    """模型返回了无法解析/不符合预期的内容。"""
