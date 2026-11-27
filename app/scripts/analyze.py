"""命令行：给一份合同做体检。

用法：
    python -m app.scripts.analyze data/samples/sample_contract.txt
    python -m app.scripts.analyze data/samples/sample_contract.txt --json data/output/report.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# 支持 `python app/scripts/analyze.py ...` 直接运行
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.domain.report import Report  # noqa: E402
from app.domain.rules import analyze  # noqa: E402
from app.parsing.loader import load_text  # noqa: E402
from app.parsing.segmenter import split_clauses  # noqa: E402

SEVERITY_TITLES = {
    "high": "必须处理",
    "medium": "建议修改",
    "low": "可以留意",
}


def _print_report(report: Report, source: Path, clause_count: int, char_count: int) -> None:
    print()
    print("=" * 62)
    print("  安居签 · 合同体检 v0.1")
    print("=" * 62)
    print(f"  文件：{source.name}")
    print(f"  条款：{clause_count} 条｜正文：{char_count} 字")
    print(f"  评分：{report.score} / 100（{report.grade}）")
    print(
        f"  风险：高 {report.counts['high']}｜中 {report.counts['medium']}"
        f"｜低 {report.counts['low']}"
    )
    if report.facts:
        facts = "｜".join(f"{k} {v}" for k, v in report.facts.items())
        print(f"  识别：{facts}")

    print()
    print("【一句话】", end="")
    if report.counts["high"] > 0:
        print(f"这份合同有 {report.counts['high']} 处高风险，建议先改再签。")
    elif report.counts["medium"] > 0:
        print("没有致命条款，但有几处需要在签字前谈清楚。")
    else:
        print("没有发现明显问题，仍建议保留交接清单和付款凭证。")

    if report.top_actions:
        print()
        print("【先做这三件事】")
        for index, action in enumerate(report.top_actions, start=1):
            print(f"  {index}. {action}")

    for severity in ("high", "medium", "low"):
        group = [f for f in report.findings if f.severity == severity]
        if not group:
            continue
        print()
        print(f"【{SEVERITY_TITLES[severity]}｜{len(group)} 条】")
        for index, finding in enumerate(group, start=1):
            if finding.clause_index is None:
                clause = "全文"
            elif finding.clause_index == 0:
                clause = "文首"
            else:
                clause = f"第{finding.clause_index}条"
            print(f"  {index}. [{severity}] {finding.title}（{clause}）")
            if finding.quote:
                print(f"     原文：{finding.quote}")
            if finding.reason:
                print(f"     为什么：{finding.reason}")
            if finding.advice:
                print(f"     建议：{finding.advice}")
            if finding.law_refs:
                print(f"     依据：{'、'.join(finding.law_refs)}")

    print()
    print("-" * 62)
    print("  以上为合同风险提示，不构成法律意见；重大纠纷请咨询执业律师。")
    print()


def main() -> int:
    # Windows 控制台默认 GBK，统一成 UTF-8，避免中文乱码
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="安居签 · 租房合同体检")
    parser.add_argument("file", type=Path, help="合同文件（.txt/.md/.docx/.pdf）")
    parser.add_argument("--json", type=Path, default=None, help="把完整报告写成 JSON")
    args = parser.parse_args()

    try:
        text = load_text(args.file)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"读取失败：{exc}", file=sys.stderr)
        return 2

    clauses = split_clauses(text)
    if not clauses:
        print("没有从文件里读到有效条款，请检查文件内容。", file=sys.stderr)
        return 2

    report = analyze(clauses)
    char_count = sum(clause.char_count for clause in clauses)
    clause_count = sum(1 for clause in clauses if clause.index > 0)

    _print_report(report, args.file, clause_count, char_count)

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "source": str(args.file),
            "clause_count": len(clauses),
            "char_count": char_count,
            "report": report.to_dict(),
        }
        args.json.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"完整报告已写入：{args.json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
