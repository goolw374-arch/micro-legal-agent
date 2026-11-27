"""隐私最小化测试。"""

from __future__ import annotations

import unittest

from app.privacy.redact import redact_text, safe_fields


class PrivacyTest(unittest.TestCase):
    def test_redact_text(self) -> None:
        text = "甲方陈文俊 电话13800138000 身份证440101199001011234 邮箱a@b.com"
        result = redact_text(text)

        self.assertNotIn("13800138000", result)
        self.assertNotIn("440101199001011234", result)
        self.assertNotIn("a@b.com", result)
        self.assertIn("陈文俊", result)  # 姓名靠字段过滤/人工打码，不做正则

    def test_safe_fields(self) -> None:
        fields = {
            "rent_monthly": 1500,
            "city": "广州",
            "landlord": "陈文俊",
            "tenant": "黄志光",
            "address": "某市某区",
            "phone": "13800138000",
            "_meta": {"rent_monthly": {}},
        }
        self.assertEqual(safe_fields(fields), {"rent_monthly": 1500, "city": "广州"})


if __name__ == "__main__":
    unittest.main()
