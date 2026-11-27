"""合同审查 CLI。

用法：
    python -m app.scripts.review_contract
    python -m app.scripts.review_contract --contract path/to/contract.txt --fields path/to/fields.json
    python -m app.scripts.review_contract --no-llm          # 只跑规则，不联网
    python -m app.scripts.review_contract --json out.json   # 同时输出 JSON
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.domain.taxonomy import SEVERITY_LABEL  # noqa: E402
from app.llm import LLMClient, LLMConfig, LLMConfigError, LLMError  # noqa: E402
from app.review import ReviewConfig, ReviewResult, review_contract  # noqa: E402

DEFAULT_CONTRACT = (
    PROJECT_ROOT
    / "data/samples/private/contracts/c001_gz_1page/transcript.txt"
)
DEFAULT_LAW = PROJECT_ROOT / "data/laws/national/civil_code.jsonl"
EXTRA_LAW_PATHS = tuple(
    path
    for path in (
        PROJECT_ROOT / "data/laws/national/housing_rental_regulation_2025.jsonl",
        PROJECT_ROOT / "data/laws/interpretations/contract_general_2023.jsonl",
        PROJECT_ROOT / "data/laws/interpretations/lease_2020.jsonl",
    )
    if path.exists()
)
LOCAL_LAW_DIR = PROJECT_ROOT / "data/laws/local"


def _load_fields(path: Path | None) -> dict:
    if path is None or not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _print_result(result: ReviewResult) -> None:
    report = result.report
    stats = result.stats

    print("=" * 64)
    print(
        f"合同：{result.contract_id}｜条款 {stats['clauses']}｜"
        f"LLM 调用 {stats['llm_calls']}（重排 {stats['rerank_calls']}）｜findings {stats['merged_findings']}"
    )
    print(
        f"评分：{report.score} / {report.grade}｜"
        f"高 {report.counts['high']}｜中 {report.counts['medium']}｜低 {report.counts['low']}"
    )
    verified = result.fields.get("verified")
    print(f"字段：{'已确认' if verified else '待确认'}")
    print(
        f"校验：quote {stats['quote_verified']}/{stats['merged_findings']}｜"
        f"citation {stats['citation_verified']}/{stats['merged_findings']}｜"
        f"support {stats['support_verified']}/{stats['merged_findings']}｜"
        f"dropped {stats['dropped']}"
    )
    print("=" * 64)

    for item in result.findings:
        finding = item.finding
        label = SEVERITY_LABEL[finding.severity]
        clause = f"第{finding.clause_index}条" if finding.clause_index is not None else "全文"
        print(f"[{label}] {finding.title}（{clause}）")
        if finding.quote:
            print(f"  原文：{finding.quote}")
        if finding.reason:
            print(f"  理由：{finding.reason}")
        if finding.advice:
            print(f"  建议：{finding.advice}")
        if finding.law_refs:
            mark = "OK" if item.citation_verified else "未验证"
            print(f"  法条：{'、'.join(finding.law_refs)} [{mark}]")
        print(
            f"  来源：{item.source}｜置信度 {item.confidence:.2f}｜"
            f"quote {'OK' if item.quote_verified else 'FAIL'}｜"
            f"support {'OK' if item.support_verified else 'FAIL'}"
        )
        if item.note:
            print(f"  备注：{item.note}")
        print("-" * 64)

    if stats["errors"]:
        print("LLM 错误：")
        for error in stats["errors"]:
            print(f"  - {error}")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="合同审查 v0")
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--fields", type=Path, default=None)
    parser.add_argument("--law", type=Path, default=DEFAULT_LAW)
    parser.add_argument("--json", type=Path, default=None, dest="json_out")
    parser.add_argument("--contract-id", default=None)
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument("--candidates", type=int, default=7)
    parser.add_argument("--rerank", action="store_true", help="开启 LLM 法条重排（实验）")
    parser.add_argument("--group", action="store_true", help="开启按风险类别分组检索（实验）")
    parser.add_argument("--vector", action="store_true", help="开启 BGE/TF-IDF 向量重排（实验）")
    parser.add_argument("--hints", action="store_true", help="开启分类 curated 法条提示（实验）")
    parser.add_argument("--max-clauses", type=int, default=20)
    parser.add_argument("--no-llm", action="store_true", help="只跑规则层，不调用模型")
    args = parser.parse_args()

    if not args.contract.exists():
        print(f"合同文件不存在：{args.contract}", file=sys.stderr)
        return 2

    fields_path = args.fields
    if fields_path is None:
        candidate = args.contract.parent / "fields.json"
        if candidate.exists():
            fields_path = candidate

    fields = _load_fields(fields_path)
    contract_id = args.contract_id or args.contract.parent.name
    text = args.contract.read_text(encoding="utf-8")

    client = None
    if not args.no_llm:
        try:
            client = LLMClient(LLMConfig.from_env())
        except LLMConfigError as exc:
            print(f"配置缺失：{exc}", file=sys.stderr)
            return 2

    config = ReviewConfig(
        law_path=args.law,
        law_paths=(args.law,)
        + EXTRA_LAW_PATHS
        + (
            tuple(sorted(LOCAL_LAW_DIR.glob("*.jsonl")))
            if args.law == DEFAULT_LAW and LOCAL_LAW_DIR.exists()
            else ()
        ),
        top_k=args.top_k,
        retrieval_candidates=args.candidates,
        llm_rerank=not args.no_llm and args.rerank,
        grouped_retrieval=args.group,
        use_vector=args.vector,
        use_category_hints=args.hints,
        rerank_limit=args.top_k,
        max_clauses=args.max_clauses,
        use_llm=not args.no_llm,
    )

    try:
        result = review_contract(
            text,
            contract_id=contract_id,
            fields=fields,
            client=client,
            config=config,
        )
    except LLMError as exc:
        print(f"调用失败：{exc}", file=sys.stderr)
        return 1

    _print_result(result)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"JSON 已写入：{args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
