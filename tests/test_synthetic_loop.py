from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.scripts import synthetic_loop


class SyntheticLoopLeakTest(unittest.TestCase):
    def test_public_rejects_answer_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "syn_test.json").write_text(
                json.dumps(
                    {
                        "case_id": "syn_test",
                        "contract_text": "合同",
                        "fields": {},
                        "answer": {"findings": []},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            with patch.object(synthetic_loop, "PUBLIC_DIR", directory):
                with self.assertRaises(RuntimeError):
                    synthetic_loop._load_public("syn_test")

    def test_public_accepts_clean_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "syn_clean.json").write_text(
                json.dumps(
                    {
                        "case_id": "syn_clean",
                        "contract_text": "合同",
                        "fields": {"city": "广州"},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            with patch.object(synthetic_loop, "PUBLIC_DIR", directory):
                public = synthetic_loop._load_public("syn_clean")
            self.assertEqual(public["case_id"], "syn_clean")
            self.assertNotIn("answer", public)


if __name__ == "__main__":
    unittest.main()
