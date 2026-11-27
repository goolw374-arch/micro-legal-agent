"""用 RapidOCR 把合同图片转成文本。

用法：
    .venv-ocr\\Scripts\\python.exe scripts/ocr_contract.py <image> --out <txt>

说明：
- 只做 OCR，不判断合同好坏；
- 输出按行保存，方便后续 split_clauses；
- 低置信度行会打印出来，方便人工复核。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _load_engine():
    try:
        from rapidocr import RapidOCR
    except ImportError:
        from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def _extract(result) -> tuple[list[str], list[float]]:
    # RapidOCR 3.x: RapidOCROutput(txts=..., scores=..., boxes=...)
    if hasattr(result, "txts"):
        texts = list(result.txts or [])
        scores = [float(score) for score in (result.scores or [])]
        return texts, scores

    # 旧版： (items, elapse)，items = [[box, text, score], ...]
    if isinstance(result, tuple):
        items = result[0] or []
        return [item[1] for item in items], [float(item[2]) for item in items]

    # 兜底：list[[box, text, score]]
    items = list(result or [])
    return [item[1] for item in items], [float(item[2]) for item in items]


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="合同图片 OCR")
    parser.add_argument("image", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--min-score", type=float, default=0.0)
    args = parser.parse_args()

    if not args.image.exists():
        print(f"图片不存在：{args.image}", file=sys.stderr)
        return 2

    engine = _load_engine()
    result = engine(str(args.image))
    texts, scores = _extract(result)

    if not texts:
        print("没有识别到文字。", file=sys.stderr)
        return 2

    kept: list[str] = []
    low: list[tuple[str, float]] = []
    for text, score in zip(texts, scores):
        text = text.strip()
        if not text:
            continue
        if score < args.min_score:
            continue
        kept.append(text)
        if score < 0.75:
            low.append((text, score))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(kept), encoding="utf-8")

    print(f"图片：{args.image.name}")
    print(f"识别行数：{len(kept)}｜平均置信度：{sum(scores) / len(scores):.3f}")
    print(f"输出：{args.out}")
    print("--- 前 10 行 ---")
    for line in kept[:10]:
        print(line)
    if low:
        print("--- 低置信度（<0.75）---")
        for text, score in low[:10]:
            print(f"{score:.2f}  {text}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
