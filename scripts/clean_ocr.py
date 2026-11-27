"""清洗 OCR 文本里的手机状态栏噪声。

保留合同正文；去掉 22:28、KB/S、4G 5G、60、1/1、X 这类行。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

STATUS_RE = re.compile(
    r"^(?:"
    r"\d{1,2}:\d{2}\d?|"
    r"(?:KB|MB)/[sS]|"
    r"\d{1,3}\s*[45]G\s*[45]G|"
    r"\d{1,3}|"
    r"[X×]|"
    r"\d+/\d+"
    r")$"
)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="清洗 OCR 状态栏噪声")
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    lines = args.input.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if line.strip() and not STATUS_RE.match(line.strip())]
    removed = len(lines) - len(kept)

    args.out.write_text("\n".join(kept), encoding="utf-8")
    print(f"{args.input.name} -> {args.out.name}：保留 {len(kept)} 行，删除 {removed} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
