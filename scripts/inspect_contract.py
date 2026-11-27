"""检查一份合同能不能被读取、切分。

用法：
    python scripts/inspect_contract.py data/samples/sample_contract.txt
    python scripts/inspect_contract.py data/samples/private/c001.pdf --show 15

它不判断合同好坏，只看“解析层”是否健康：
- 能不能读出文本（扫描件没有文本层会失败）；
- 切出多少条；
- 有没有过短/过长的条款；
- 标题是否重复。
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.parsing.loader import load_text  # noqa: E402
from app.parsing.segmenter import split_clauses  # noqa: E402


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="检查合同解析/切分质量")
    parser.add_argument("file", type=Path)
    parser.add_argument("--show", type=int, default=10, help="显示前 N 条")
    args = parser.parse_args()

    try:
        text = load_text(args.file)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"读取失败：{exc}", file=sys.stderr)
        return 2

    clauses = split_clauses(text)
    if not clauses:
        print("没有切出任何条款。", file=sys.stderr)
        return 2

    total_chars = sum(clause.char_count for clause in clauses)
    avg_chars = total_chars / len(clauses)

    print("=" * 56)
    print(f"文件：{args.file.name}")
    print(f"正文字符：{len(text)}｜条款：{len(clauses)}｜平均每条：{avg_chars:.1f} 字")
    print("=" * 56)

    for clause in clauses[: args.show]:
        heading = clause.heading.replace("\n", " ")[:42]
        print(f"[{clause.index:>2}] {heading:<44} {clause.char_count:>4} 字")
    if len(clauses) > args.show:
        print(f"... 还有 {len(clauses) - args.show} 条")

    warnings: list[str] = []
    tiny = [clause for clause in clauses if clause.char_count < 10]
    huge = [clause for clause in clauses if clause.char_count > 2000]
    if len(text) < 500:
        warnings.append("正文少于 500 字：可能是扫描件没有文本层，或读取失败")
    if len(clauses) < 5:
        warnings.append("条款少于 5 条：检查编号格式（第X条/一、/1.）")
    if tiny:
        warnings.append(f"{len(tiny)} 条少于 10 字：可能是标题被单独切开")
    if huge:
        warnings.append(f"{len(huge)} 条超过 2000 字：可能把多条合并了")

    headings = [clause.heading for clause in clauses if clause.heading]
    duplicates = [name for name, count in Counter(headings).items() if count > 1]
    if duplicates:
        warnings.append(f"标题重复：{duplicates[:3]}")

    print("-" * 56)
    if warnings:
        print("需要人工看一眼：")
        for warning in warnings:
            print(f"  - {warning}")
    else:
        print("没有明显异常；仍需人工抽 3–5 条核对原文。")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
