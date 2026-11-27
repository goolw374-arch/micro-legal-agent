"""LLM 客户端测试：不联网，用假 transport 覆盖成功/重试/失败路径。"""

from __future__ import annotations

import json
import unittest
import urllib.error

from app.llm import LLMClient, LLMConfig, LLMConfigError, LLMError, LLMResponseError


def _config(**overrides) -> LLMConfig:
    values = {
        "base_url": "https://example.invalid/v1",
        "api_key": "test-key",
        "model": "deepseek-chat",
        "timeout": 5,
        "max_retries": 2,
        "retry_backoff": 0,
    }
    values.update(overrides)
    return LLMConfig(**values)


def _ok_response(content: str = '{"ok": true}') -> dict:
    return {
        "model": "deepseek-chat",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 4},
    }


class LLMClientTest(unittest.TestCase):
    def test_parses_json_and_usage(self) -> None:
        captured = {}

        def transport(url, headers, payload, timeout):
            captured["url"] = url
            captured["payload"] = payload
            return _ok_response()

        client = LLMClient(_config(), transport=transport)
        result = client.complete_json(system="只输出 JSON", user="ping")

        self.assertTrue(result.data["ok"])
        self.assertEqual(result.prompt_tokens, 10)
        self.assertEqual(result.completion_tokens, 4)
        self.assertEqual(captured["url"], "https://example.invalid/v1/chat/completions")
        self.assertEqual(captured["payload"]["response_format"], {"type": "json_object"})
        self.assertEqual(captured["payload"]["temperature"], 0)

    def test_missing_key_raises(self) -> None:
        client = LLMClient(_config(api_key=""), transport=lambda *a: _ok_response())
        with self.assertRaises(LLMConfigError):
            client.complete_json(system="JSON", user="ping")

    def test_retries_on_500(self) -> None:
        calls = {"n": 0}

        def transport(url, headers, payload, timeout):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(url, 500, "server error", None, None)
            return _ok_response()

        client = LLMClient(_config(), transport=transport)
        result = client.complete_json(system="JSON", user="ping")

        self.assertEqual(result.attempts, 2)
        self.assertEqual(calls["n"], 2)

    def test_401_is_not_retried(self) -> None:
        calls = {"n": 0}

        def transport(url, headers, payload, timeout):
            calls["n"] += 1
            raise urllib.error.HTTPError(url, 401, "unauthorized", None, None)

        client = LLMClient(_config(), transport=transport)
        with self.assertRaises(LLMError):
            client.complete_json(system="JSON", user="ping")
        self.assertEqual(calls["n"], 1)

    def test_invalid_json_raises(self) -> None:
        client = LLMClient(_config(), transport=lambda *a: _ok_response("not json"))
        with self.assertRaises(LLMResponseError):
            client.complete_json(system="JSON", user="ping")

    def test_non_object_json_raises(self) -> None:
        client = LLMClient(_config(), transport=lambda *a: _ok_response("[1, 2, 3]"))
        with self.assertRaises(LLMResponseError):
            client.complete_json(system="JSON", user="ping")


if __name__ == "__main__":
    unittest.main()
