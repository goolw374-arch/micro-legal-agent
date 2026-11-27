"""命令行：合同 vs 聊天，输出三色冲突卡。

用法：
    python -m app.scripts.analyze data/samples/sample_contract.txt --json data/output/report.json
    python -m app.scripts.evidence_check --report data/output/report.json --chat data/samples/sample_chat.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.domain.evidence import (  # noqa: E402
    STANCE_LABEL,
    Commitment,
    detect_conflicts,
    positions_from_report,
    summary,
)

LEVEL_LABEL = {"red": "红", "yellow": "黄", "green": "绿"}
LEVEL_TITLE = {"red": "必须处理", "yellow": "建议补书面", "green": "一致"}
STRENGTH_LABEL = {"weak": "弱", "medium": "中", "strong": "强"}


def _load_commitments(path: Path) -> list[Commitment]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("聊天承诺文件必须是 JSON 数组")
    return [
        Commitment(
            topic=item["topic"],
            speaker=item.get("speaker", "未知"),
            stance=item["stance"],
            content=item.get("content", ""),
            timestamp=item.get("timestamp", ""),
            strength=item.get("strength", "medium"),
            gaps=tuple(item.get("gaps", [])),
        )
        for item in raw
    ]


def _print(conflicts, counts) -> None:
    print()
    print("=" * 62)
    print("  安居签 · 合同 vs 聊天")
    print("=" * 62)
    print(f"  红 {counts['red']}｜黄 {counts['yellow']}｜绿 {counts['green']}")
    print()

    for level in ("red", "yellow", "green"):
        group = [c for c in conflicts if c.level == level]
        if not group:
            continue
        print(f"【{LEVEL_LABEL[level]}｜{LEVEL_TITLE[level]}｜{len(group)} 条】")
        for index, conflict in enumerate(group, start=1):
            clause = (
                f"第{conflict.contract.clause_index}条"
                if conflict.contract.clause_index
                else "未约定"
            )
            contract_label = STANCE_LABEL.get(conflict.contract.stance, conflict.contract.stance)
            commitment_label = STANCE_LABEL.get(conflict.commitment.stance, conflict.commitment.stance)
            strength = STRENGTH_LABEL.get(conflict.commitment.strength, conflict.commitment.strength)
            print(f"  {index}. {conflict.title}")
            print(f"     合同：{clause} · {contract_label}")
            print(
                f"     聊天：{conflict.commitment.speaker} · "
                f"{conflict.commitment.content}（{conflict.commitment.timestamp}，"
                f"证据强度 {strength}）"
            )
            print(f"     承诺：{commitment_label}")
            print(f"     建议：{conflict.suggestion}")
        print()

    print("-" * 62)
    print("  以上为证据整理建议，不构成法律意见；重大纠纷请咨询执业律师。")
    print()


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="合同 vs 聊天：冲突检测")
    parser.add_argument("--report", type=Path, required=True, help="analyze --json 生成的文件")
    parser.add_argument("--chat", type=Path, required=True, help="结构化聊天承诺 JSON")
    parser.add_argument("--json", type=Path, default=None, help="把结果写成 JSON")
    args = parser.parse_args()

    try:
        payload = json.loads(args.report.read_text(encoding="utf-8"))
        report = payload.get("report", payload)
        commitments = _load_commitments(args.chat)
    except (FileNotFoundError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"读取失败：{exc}", file=sys.stderr)
        return 2

    positions = positions_from_report(report)
    conflicts = detect_conflicts(positions, commitments)
    counts = summary(conflicts)

    _print(conflicts, counts)

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps(
                {
                    "summary": counts,
                    "positions": {
                        key: {"stance": pos.stance, "clause_index": pos.clause_index}
                        for key, pos in positions.items()
                    },
                    "conflicts": [c.to_dict() for c in conflicts],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"结果已写入：{args.json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
