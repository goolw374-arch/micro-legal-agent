"""PII 最小化。

原则：
- 姓名、身份证、电话、地址不进入模型提示词，也不进入公开报告；
- 分析只需要角色（甲方/乙方）和金额/日期，不需要真实姓名；
- 原件留在本地 private/，需要时人工查看。
"""

from __future__ import annotations

import re
from typing import Any

_ID_RE = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
_PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

SENSITIVE_KEYS = {
    "landlord",
    "tenant",
    "address",
    "phone",
    "id",
    "id_number",
    "id_card",
    "parties",
    "name",
}


def redact_text(text: str) -> str:
    """把身份证、电话、邮箱替换成占位符。姓名不做正则，靠字段过滤/人工打码。"""
    text = _ID_RE.sub("[身份证]", text or "")
    text = _PHONE_RE.sub("[电话]", text)
    text = _EMAIL_RE.sub("[邮箱]", text)
    return text


def safe_fields(fields: dict[str, Any]) -> dict[str, Any]:
    """只保留可进入模型/报告的非敏感字段。"""
    return {
        key: value
        for key, value in (fields or {}).items()
        if key.lower() not in SENSITIVE_KEYS
        and not key.startswith("_")
        and isinstance(value, (str, int, float))
    }
