"""合成数据闭环：出题 → 封存答案 → 解题 → 裁判打分。

关键防泄漏设计：
1. 出题器写两份文件：
   - data/synthetic/public/<case>.json   只含合同 + 字段（解题器唯一输入）
   - data/synthetic/sealed/<case>.json   只含答案（裁判唯一输入）
2. 解题器只接收 public 路径；代码里显式断言 public 不含 answer/traps。
3. 裁判只读 sealed + prediction，不把答案传回解题器。
4. 答案带 SHA-256，判分前校验没被改过。

用法：
    python -m app.scripts.synthetic_loop generate --count 3
    python -m app.scripts.synthetic_loop solve --case syn_...
    python -m app.scripts.synthetic_loop judge --case syn_...
    python -m app.scripts.synthetic_loop run --count 3
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.domain.taxonomy import CATEGORY_BY_ID, ISSUE_KEYS  # noqa: E402
from app.llm import LLMClient, LLMConfig, LLMConfigError, LLMError  # noqa: E402
from app.llm.config import load_dotenv  # noqa: E402
from app.parsing.segmenter import split_clauses  # noqa: E402
from app.privacy.redact import redact_text  # noqa: E402
from app.rag.loader import load_law_articles  # noqa: E402
from app.review import ReviewConfig, review_contract  # noqa: E402
from app.review.text import cn_to_int  # noqa: E402
from app.review.verifier import LawIndex, parse_ref, verify_quote  # noqa: E402

ROOT = PROJECT_ROOT
SYNTH = ROOT / "data/synthetic"
PUBLIC_DIR = SYNTH / "public"
SEALED_DIR = SYNTH / "sealed"
PRED_DIR = SYNTH / "predictions"
SCORE_DIR = SYNTH / "scores"

LAW_FILES = [
    ROOT / "data/laws/national/civil_code.jsonl",
    ROOT / "data/laws/national/housing_rental_regulation_2025.jsonl",
    ROOT / "data/laws/interpretations/contract_general_2023.jsonl",
    ROOT / "data/laws/interpretations/lease_2020.jsonl",
    ROOT / "data/laws/local/beijing_rental_regulation.jsonl",
    ROOT / "data/laws/local/guangzhou_housing_rental_regulation.jsonl",
    ROOT / "data/laws/local/shanghai_rental_regulation.jsonl",
]

ALLOWED_LAW_REFS = (
    "民法典第703条",
    "民法典第704条",
    "民法典第705条",
    "民法典第708条",
    "民法典第709条",
    "民法典第711条",
    "民法典第712条",
    "民法典第713条",
    "民法典第716条",
    "民法典第718条",
    "民法典第721条",
    "民法典第722条",
    "民法典第731条",
    "民法典第733条",
    "民法典第734条",
    "民法典第585条",
    "民法典第562条",
    "民法典第496条",
    "民法典第497条",
    "民法典第498条",
    "民法典第506条",
    "住房租赁条例第7条",
    "住房租赁条例第8条",
    "住房租赁条例第10条",
    "住房租赁条例第35条",
)

# 非陷阱类别必须在合同里出现，避免“合同本身缺条款、裁判却只认 3 个陷阱”
STANDARD_TERMS = {
    "parties": ("甲方", "出租人", "产权"),
    "deposit": ("押金", "保证金"),
    "rent": ("租金",),
    "term": ("租期", "租赁期限"),
    "penalty": ("违约金", "解除"),
    "repair": ("维修",),
    "utilities": ("水费", "电费", "水电", "燃气", "物业"),
    "sublet": ("转租",),
    "handover": ("交接", "验收", "清单"),
    "safety": ("消防", "备案", "安全"),
    "dispute": ("争议", "法院", "仲裁"),
}

_SYSTEM = f"""你是租房合同“出题器”。生成一份**合成的**住宅租赁合同，并给出结构化答案。

要求：
1. 合同必须是中文，800–1500 字，包含“第1条 … 第N条”的条款标题。
2. 生成 2–4 个明确陷阱，必须能在条款原文中找到。
3. 只输出 JSON，不要 Markdown。
4. 不要出现真实姓名、身份证号、手机号、邮箱；姓名用“甲方/乙方/张某”，地址用“某市某区”。
5. 合同必须包含常规条款：押金、租金、租期、违约金/解除、维修、水电燃气/物业、转租、交接/验收、安全/备案、争议解决。
6. 如果某一类正是陷阱（例如故意不写交接清单），可以缺失，但必须在 traps 里列出；其余常规条款不要无故缺失。
4. category_id 只能从：{", ".join(CATEGORY_BY_ID)}。
5. issue_key 必须是对应类别的标准 key：{json.dumps(ISSUE_KEYS, ensure_ascii=False)}。
6. law_refs 只能从：{", ".join(ALLOWED_LAW_REFS)}。
7. must_quote 必须是对应条款的连续原文，不能改写。
8. article_no 从 1 开始，对应“第X条”。

JSON 结构：
{{
  "contract_text": "房屋租赁合同\\n第1条 ...\\n第2条 ...",
  "fields": {{"city": "广州", "rent_monthly": 1500, "deposit": 1500, "lease_start": "2026-04-20", "lease_end": "2026-07-19"}},
  "traps": [
    {{
      "category_id": "deposit",
      "issue_key": "deposit_timeline",
      "article_no": 3,
      "severity": "medium",
      "title": "押金退还未约定时限",
      "must_quote": "验收无误后退还押金",
      "law_refs": ["民法典第733条"]
    }}
  ]
}}"""


def _client() -> LLMClient:
    load_dotenv(ROOT / ".env")
    return LLMClient(LLMConfig.from_env())


def _law_index() -> LawIndex:
    articles = []
    for path in LAW_FILES:
        if path.exists():
            articles.extend(load_law_articles(path))
    return LawIndex(articles)


def _clause_for_article(contract_text: str, article_no: int):
    clauses = split_clauses(contract_text)
    for clause in clauses:
        match = re.search(r"第([零〇一二三四五六七八九十百千\d]+)条", clause.heading)
        if match and cn_to_int(match.group(1)) == article_no:
            return clause
    return None


def _validate_case(data: dict, law_index: LawIndex) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    contract_text = redact_text(data.get("contract_text") or "")
    if not isinstance(contract_text, str) or len(contract_text) < 300:
        return None, ["contract_text 太短或不是字符串"]

    fields = data.get("fields") if isinstance(data.get("fields"), dict) else {}
    if not fields.get("city"):
        errors.append("fields.city 缺失")

    traps = data.get("traps")
    if not isinstance(traps, list) or not 1 <= len(traps) <= 4:
        return None, ["traps 必须是 1–4 条"]

    findings: list[dict] = []
    for index, trap in enumerate(traps):
        if not isinstance(trap, dict):
            errors.append(f"trap {index}: 不是对象")
            continue
        category = trap.get("category_id")
        if category not in CATEGORY_BY_ID:
            errors.append(f"trap {index}: category 非法 {category}")
            continue
        issue_key = trap.get("issue_key")
        if issue_key not in ISSUE_KEYS.get(category, ()):
            errors.append(f"trap {index}: issue_key 非法 {issue_key}")
            continue
        severity = trap.get("severity")
        if severity not in ("high", "medium", "low"):
            errors.append(f"trap {index}: severity 非法")
            continue
        try:
            article_no = int(trap.get("article_no"))
        except (TypeError, ValueError):
            errors.append(f"trap {index}: article_no 非法")
            continue

        clause = _clause_for_article(contract_text, article_no)
        if clause is None:
            errors.append(f"trap {index}: 找不到第 {article_no} 条")
            continue

        quote = trap.get("must_quote")
        if not isinstance(quote, str) or not verify_quote(quote, clause.text):
            errors.append(f"trap {index}: must_quote 不在第 {article_no} 条原文中")
            continue

        refs = trap.get("law_refs")
        if not isinstance(refs, list) or not refs:
            errors.append(f"trap {index}: law_refs 为空")
            continue
        bad_refs = [ref for ref in refs if not law_index.has_ref(str(ref))]
        if bad_refs:
            errors.append(f"trap {index}: 法条不在库中 {bad_refs}")
            continue

        title = trap.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"trap {index}: title 为空")
            continue

        findings.append(
            {
                "category_id": category,
                "issue_key": issue_key,
                "severity": severity,
                "title": title.strip(),
                "article_no": article_no,
                "clause_index": clause.index,
                "must_quote": quote,
                "law_refs": [str(ref) for ref in refs],
            }
        )

    if errors:
        return None, errors

    trap_categories = {finding["category_id"] for finding in findings}
    for category_id, terms in STANDARD_TERMS.items():
        if category_id in trap_categories:
            continue
        if not any(term in contract_text for term in terms):
            errors.append(f"缺少标准条款：{category_id}（未在 traps 中声明）")

    if errors:
        return None, errors
    return {"contract_text": contract_text, "fields": fields, "findings": findings}, []


def generate_one(client: LLMClient, law_index: LawIndex, index: int) -> str:
    spec = random.choice(
        [
            "广州 / 3 个月短租 / 押一付二 / 个人房东",
            "北京 / 1 年整租 / 押一付三 / 个人房东",
            "深圳 / 合租 / 二房东 / 月付",
            "上海 / 1 年整租 / 押一付一 / 公寓",
            "昆明 / 1 年整租 / 半年付 / 个人房东",
        ]
    )
    user = f"""本次出题场景：{spec}

请生成合同和 2–4 个陷阱，只输出 JSON。"""

    last_errors: list[str] = []
    for _ in range(3):
        try:
            result = client.complete_json(system=_SYSTEM, user=user)
        except LLMError as exc:
            last_errors = [str(exc)]
            continue

        normalized, errors = _validate_case(result.data, law_index)
        if normalized is not None:
            case_id = f"syn_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{index:03d}"
            public = {
                "case_id": case_id,
                "contract_text": normalized["contract_text"],
                "fields": normalized["fields"],
            }
            answer_payload = {
                "case_id": case_id,
                "findings": normalized["findings"],
            }
            answer_hash = hashlib.sha256(
                json.dumps(answer_payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()
            sealed = {**answer_payload, "answer_sha256": answer_hash, "created_at": datetime.now().isoformat()}

            PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
            SEALED_DIR.mkdir(parents=True, exist_ok=True)
            (PUBLIC_DIR / f"{case_id}.json").write_text(
                json.dumps(public, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            (SEALED_DIR / f"{case_id}.json").write_text(
                json.dumps(sealed, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"generated {case_id} traps={len(normalized['findings'])}")
            return case_id

        last_errors = errors

    raise RuntimeError("出题失败：" + "；".join(last_errors))


def _load_public(case_id: str) -> dict:
    path = PUBLIC_DIR / f"{case_id}.json"
    public = json.loads(path.read_text(encoding="utf-8"))
    # 防泄漏硬断言：解题器输入里不能有任何答案字段
    for forbidden in ("answer", "traps", "findings", "must_quote", "answer_sha256"):
        if forbidden in public:
            raise RuntimeError(f"public case 泄漏了答案字段：{forbidden}")
    return public


def solve_case(case_id: str) -> dict:
    public = _load_public(case_id)
    load_dotenv(ROOT / ".env")
    client = LLMClient(LLMConfig.from_env())
    config = ReviewConfig(
        law_path=LAW_FILES[0],
        law_paths=tuple(LAW_FILES),
        top_k=4,
        retrieval_candidates=4,
        use_llm=True,
    )
    result = review_contract(
        public["contract_text"],
        contract_id=case_id,
        fields=public.get("fields") or {},
        client=client,
        config=config,
    )
    prediction = {
        "case_id": case_id,
        "findings": [
            {
                "category_id": item.finding.category_id,
                "severity": item.finding.severity,
                "title": item.finding.title,
                "clause_index": item.finding.clause_index,
                "quote": item.finding.quote,
                "law_refs": list(item.finding.law_refs),
                "quote_verified": item.quote_verified,
                "citation_verified": item.citation_verified,
            }
            for item in result.findings
        ],
        "score": result.report.score,
        "grade": result.report.grade,
    }
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    (PRED_DIR / f"{case_id}.json").write_text(
        json.dumps(prediction, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"solved {case_id} findings={len(prediction['findings'])}")
    return prediction


def judge_case(case_id: str) -> dict:
    sealed = json.loads((SEALED_DIR / f"{case_id}.json").read_text(encoding="utf-8"))
    prediction = json.loads((PRED_DIR / f"{case_id}.json").read_text(encoding="utf-8"))

    # 校验答案没被改过
    payload = {"case_id": sealed["case_id"], "findings": sealed["findings"]}
    current_hash = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    if current_hash != sealed.get("answer_sha256"):
        raise RuntimeError("答案哈希不一致，拒绝判分")

    gold = sealed["findings"]
    pred = prediction["findings"]
    used: set[int] = set()
    tp = 0
    severity_ok = 0
    clause_ok = 0
    high_gold = 0
    high_hit = 0
    fn: list[dict] = []

    for item in gold:
        if item["severity"] == "high":
            high_gold += 1
        match_index = None
        exact_clause = False
        for index, candidate in enumerate(pred):
            if index in used:
                continue
            if candidate["category_id"] != item["category_id"]:
                continue
            if candidate.get("clause_index") == item["clause_index"]:
                match_index = index
                exact_clause = True
                break
        if match_index is None:
            # 同一类别、但条款定位不同：算“类别命中、定位不准”，不直接算漏报
            for index, candidate in enumerate(pred):
                if index in used:
                    continue
                if candidate["category_id"] == item["category_id"]:
                    match_index = index
                    break
        if match_index is None:
            fn.append(item)
            continue
        used.add(match_index)
        tp += 1
        candidate = pred[match_index]
        if candidate["severity"] == item["severity"]:
            severity_ok += 1
        if exact_clause:
            clause_ok += 1
        if item["severity"] == "high" and candidate["severity"] == "high":
            high_hit += 1

    extra = [item for index, item in enumerate(pred) if index not in used]
    precision = tp / len(pred) if pred else 0.0
    recall = tp / len(gold) if gold else 0.0

    score = {
        "case_id": case_id,
        "gold": len(gold),
        "pred": len(pred),
        "tp": tp,
        "fp": len(extra),
        "fn": len(fn),
        "extra": len(extra),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "high_gold": high_gold,
        "high_hit": high_hit,
        "severity_ok": severity_ok,
        "clause_ok": clause_ok,
        "fp_titles": [item["title"] for item in extra],
        "extra_titles": [item["title"] for item in extra],
        "fn_titles": [item["title"] for item in fn],
    }
    SCORE_DIR.mkdir(parents=True, exist_ok=True)
    (SCORE_DIR / f"{case_id}.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"judged {case_id} P={precision:.0%} R={recall:.0%} "
        f"high={high_hit}/{high_gold} tp={tp} fp={len(extra)} fn={len(fn)}"
    )
    return score


def report_scores() -> dict:
    rows = []
    for path in sorted(SCORE_DIR.glob("*.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    if not rows:
        print("no scores")
        return {}

    def total(key: str) -> int:
        return sum(int(row.get(key, 0)) for row in rows)

    gold = total("gold")
    pred = total("pred")
    tp = total("tp")
    fp = total("fp")
    fn = total("fn")
    high_gold = total("high_gold")
    high_hit = total("high_hit")
    severity_ok = total("severity_ok")
    clause_ok = total("clause_ok")
    precision = tp / pred if pred else 0.0
    recall = tp / gold if gold else 0.0

    fp_counter = Counter()
    fn_counter = Counter()
    for row in rows:
        fp_counter.update(row.get("fp_titles", []))
        fn_counter.update(row.get("fn_titles", []))

    lines = [
        "# 合成题评测汇总",
        "",
        f"- 题数：{len(rows)}",
        f"- gold：{gold}｜pred：{pred}",
        f"- TP {tp}｜FP/额外 {fp}｜FN {fn}",
        f"- precision（严格）：{precision:.1%}",
        f"- recall：{recall:.1%}",
        f"- 高风险：{high_hit}/{high_gold}",
        f"- 严重度一致：{severity_ok}/{tp}",
        f"- 条款定位一致：{clause_ok}/{tp}",
        "",
        "> FP 是“答案未覆盖的额外 finding”，可能是真风险，也可能是多报；不能直接当错误，需人工抽查。",
        "",
        "## 逐题",
        "",
        "| case | gold | pred | TP | FP/额外 | FN | P | R | high |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['case_id']} | {row['gold']} | {row['pred']} | {row['tp']} | "
            f"{row['fp']} | {row['fn']} | {row['precision']:.0%} | {row['recall']:.0%} | "
            f"{row['high_hit']}/{row['high_gold']} |"
        )
    lines += ["", "## 高频额外 finding（FP）", ""]
    for title, count in fp_counter.most_common(10):
        lines.append(f"- {title} ×{count}")
    lines += ["", "## 高频漏报", ""]
    for title, count in fn_counter.most_common(10):
        lines.append(f"- {title} ×{count}")

    SYNTH.mkdir(parents=True, exist_ok=True)
    (SYNTH / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        f"summary cases={len(rows)} P={precision:.0%} R={recall:.0%} "
        f"high={high_hit}/{high_gold} tp={tp} fp={fp} fn={fn}"
    )
    print(f"report -> {SYNTH / 'REPORT.md'}")
    return {
        "cases": len(rows),
        "gold": gold,
        "pred": pred,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "high_hit": high_hit,
        "high_gold": high_gold,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="合成数据闭环（防答案泄漏）")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate")
    gen.add_argument("--count", type=int, default=1)

    solve = sub.add_parser("solve")
    solve.add_argument("--case", required=True)

    judge = sub.add_parser("judge")
    judge.add_argument("--case", required=True)

    run = sub.add_parser("run")
    run.add_argument("--count", type=int, default=3)
    run.add_argument("--report", action="store_true")

    sub.add_parser("report")

    args = parser.parse_args()

    if args.command == "generate":
        law_index = _law_index()
        client = _client()
        for index in range(args.count):
            generate_one(client, law_index, index)
        return 0

    if args.command == "solve":
        solve_case(args.case)
        return 0

    if args.command == "judge":
        judge_case(args.case)
        return 0

    if args.command == "run":
        law_index = _law_index()
        client = _client()
        for index in range(args.count):
            try:
                case_id = generate_one(client, law_index, index)
                solve_case(case_id)
                judge_case(case_id)
            except (LLMConfigError, LLMError, RuntimeError) as exc:
                print(f"case {index} failed: {exc}", file=sys.stderr)
        if args.report:
            report_scores()
        return 0

    if args.command == "report":
        report_scores()
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
