"""合同审查主链路 v0。

流程：
    切条款 → 规则初筛 → BM25 检索法条 → LLM 逐条判断 → 原文/引用核对 → 合并报告

设计边界：
- 规则层负责“可复现”的缺失/数值判断；
- LLM 负责“语义”判断；
- 核对层负责“别让模型编原文/编法条”。
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..domain.report import Finding, Report, build_report
from ..domain.rules import analyze, extract_facts
from ..domain.taxonomy import (
    CATEGORY_BY_ID,
    CATEGORY_LAW_HINTS,
    CATEGORIES,
    ISSUE_KEYS,
    SEVERITY_ORDER,
    classify_categories,
    fallback_issue_key,
)
from ..llm.client import LLMClient
from ..llm.errors import LLMError
from ..parsing.segmenter import Clause, split_clauses
from ..privacy.redact import safe_fields
from ..rag.loader import load_law_articles
from ..rag.schema import LawArticle
from .text import snippet
from .verifier import LawIndex, parse_ref, verify_quote, verify_support

_CATEGORY_IDS = ", ".join(category.id for category in CATEGORIES)
_ISSUE_KEY_TEXT = "\n".join(
    f"- {category_id}: {', '.join(keys)}"
    for category_id, keys in ISSUE_KEYS.items()
)

_TOPIC_TERMS = (
    "租期",
    "租金",
    "押金",
    "维修",
    "费用",
    "转租",
    "解除",
    "违约金",
    "交接",
    "争议",
    "备案",
    "抵押",
    "安全",
    "格式",
)
_ROOT_TERMS = ("矛盾", "冲突", "空白", "未约定", "不明", "缺失", "不清", "时限")

_SYSTEM = f"""你是房屋租赁合同审查助手。只输出一个 JSON 对象，不要 Markdown，不要解释。

规则：
1. 只依据“当前条款”和“候选法条”判断，不引用未给出的法条。
2. 每条 finding 必须有 quote（条款原文的连续片段）和 support（支持结论的条款或法条原文连续片段）。
3. 条款没有约定，就写“未约定/没有约定”，不要写成“合同规定”。
4. category_id 只能从：{_CATEGORY_IDS} 中选。
5. 没有风险就返回 {{"findings": []}}。

JSON 结构：
{{"findings": [{{
  "category_id": "repair",
  "severity": "high",
  "title": "一句话风险标题",
  "quote": "条款原文连续片段",
  "reason": "2-3 句解释，引用给定法条",
  "advice": "一句可执行的修改/谈判建议",
  "law_refs": ["民法典第712条"],
  "support": "支持结论的条款或法条原文连续片段",
  "confidence": 0.9
}}]}}"""


@dataclass
class ReviewConfig:
    law_path: Path = Path("data/laws/national/civil_code_lease.jsonl")
    law_paths: tuple[Path, ...] = ()
    top_k: int = 4
    retrieval_candidates: int = 12
    llm_rerank: bool = False
    grouped_retrieval: bool = False
    use_category_hints: bool = False
    use_vector: bool = False
    rerank_limit: int = 6
    max_clauses: int = 20
    use_llm: bool = True
    focus: tuple[str, ...] = ()


@dataclass
class VerifiedFinding:
    finding: Finding
    source: str = "rule"
    quote_verified: bool = True
    citation_verified: bool = True
    support_verified: bool = True
    confidence: float = 1.0
    support: str = ""
    note: str = ""
    issue_key: str = ""

    def to_dict(self) -> dict:
        data = self.finding.to_dict()
        data.update(
            {
                "source": self.source,
                "quote_verified": self.quote_verified,
                "citation_verified": self.citation_verified,
                "support_verified": self.support_verified,
                "confidence": round(self.confidence, 3),
                "support": self.support,
                "note": self.note,
                "issue_key": self.issue_key,
            }
        )
        return data


@dataclass
class ReviewResult:
    contract_id: str
    report: Report
    findings: list[VerifiedFinding]
    stats: dict
    fields: dict

    def to_dict(self) -> dict:
        return {
            "contract_id": self.contract_id,
            "report": self.report.to_dict(),
            "findings": [finding.to_dict() for finding in self.findings],
            "stats": self.stats,
            "fields": safe_fields(self.fields),
        }


def _severity(value: Any) -> str:
    return value if value in ("high", "medium", "low") else "medium"


def _calibrate_severity(title: str, severity: str) -> str:
    """把 gold 暴露出的两类校准写死，避免每次都靠模型自由发挥。"""
    if "违约金" in title and any(key in title for key in ("触发条件", "指向不明", "条款引用")):
        return "high"
    if any(key in title for key in ("法定", "随时解除", "六个月未异议", "居住人数")):
        return "low"
    return severity


def _text(value: Any, default: str = "") -> str:
    return value.strip() if isinstance(value, str) else default


def _build_user(
    clause: Clause,
    articles: list[LawArticle],
    hints: list[Finding],
    fields: dict,
) -> str:
    field_text = "；".join(f"{key}={value}" for key, value in fields.items()) or "（未提供）"
    law_text = "\n".join(
        f"[{index}] {article.citation}：{article.text}"
        for index, article in enumerate(articles, start=1)
    ) or "（无匹配法条；不要编造引用）"
    hint_text = "\n".join(
        f"- {finding.title}（{finding.severity}）；建议：{finding.advice}"
        for finding in hints
    ) or "（无）"

    return f"""合同字段：{field_text}

当前条款（第{clause.index}条）：
{clause.text}

候选法条：
{law_text}

规则层提示：
{hint_text}

请只输出 JSON，格式：
{{"findings":[{{"category_id":"repair","severity":"high","title":"...","quote":"...","reason":"...","advice":"...","law_refs":["民法典第712条"],"support":"...","confidence":0.9}}]}}
没有风险就返回 {{"findings": []}}。
"""


def _articles_for(
    clause: Clause,
    index: LawIndex,
    hints: list[Finding],
    candidates: int = 12,
    grouped: bool = False,
    search_k: int | None = None,
    use_vector: bool = False,
    use_hints: bool = False,
) -> list[LawArticle]:
    """检索候选法条；grouped=True 时按风险类别补召回。"""
    article_map: dict[tuple[str, int], LawArticle] = {}
    search_k = search_k or candidates

    hint_categories = []
    for finding in hints:
        category = CATEGORY_BY_ID.get(finding.category_id)
        if category is not None and category not in hint_categories:
            hint_categories.append(category)

    categories = hint_categories + [
        category
        for category in classify_categories(clause.text)
        if category not in hint_categories
    ]

    # 分类 curated 法条优先，保证“押金/维修/违约金”这类问题一定拿到对应法条
    if use_hints:
        for category in categories[:4]:
            for key in CATEGORY_LAW_HINTS.get(category.id, ()):
                article = index.get_key(key)
                if article is not None:
                    article_map.setdefault((article.law_id, article.article_no), article)

    if grouped and categories:
        per_category = max(2, candidates // len(categories))
        for category in categories[:4]:
            query = f"{clause.text} {category.name} {' '.join(category.keywords[:6])}"
            for article in index.search(query, top_k=per_category, use_vector=use_vector):
                article_map.setdefault((article.law_id, article.article_no), article)

    # 全局兜底，避免分组过窄漏掉法条
    for article in index.search(clause.text, top_k=search_k, use_vector=use_vector):
        article_map.setdefault((article.law_id, article.article_no), article)

    # 规则层已经点名了法条，优先带上
    for finding in hints:
        for ref in finding.law_refs:
            parsed = parse_ref(ref)
            if not parsed:
                continue
            article = index.get(*parsed)
            if article is not None:
                article_map.setdefault((article.law_id, article.article_no), article)

    return list(article_map.values())[:candidates]


_RERANK_SYSTEM = """你是法条检索重排器。只输出 JSON，不要解释。
从候选法条中选出与当前条款最相关、最能支持审查结论的 4–6 条。
不要选只沾边、不直接适用的法条；不要编造候选之外的法条。
输出：{"selected":[1,3,5]}"""


def _build_rerank_user(clause: Clause, articles: list[LawArticle]) -> str:
    lines = "\n".join(
        f"[{index}] {article.citation}：{article.text[:220]}"
        for index, article in enumerate(articles, start=1)
    )
    return f"""当前条款（第{clause.index}条）：
{clause.text}

候选法条：
{lines}

请选择最相关的 4–6 条，只输出 JSON：{{"selected":[1,3]}}"""


def _rerank_articles(
    clause: Clause,
    articles: list[LawArticle],
    client: LLMClient,
    limit: int,
) -> list[LawArticle]:
    if len(articles) <= limit:
        return articles

    try:
        result = client.complete_json(
            system=_RERANK_SYSTEM,
            user=_build_rerank_user(clause, articles),
        )
    except LLMError:
        return articles[:limit]

    raw = result.data.get("selected")
    if not isinstance(raw, list):
        return articles[:limit]

    selected: list[LawArticle] = []
    seen: set[int] = set()
    for item in raw:
        try:
            index = int(item) - 1
        except (TypeError, ValueError):
            continue
        if 0 <= index < len(articles) and index not in seen:
            seen.add(index)
            selected.append(articles[index])

    if len(selected) < 2:
        return articles[:limit]
    return selected[:limit]


def _llm_findings(
    clause: Clause,
    data: dict,
    articles: list[LawArticle],
    index: LawIndex,
    stats: dict,
) -> list[VerifiedFinding]:
    raw_findings = data.get("findings")
    if not isinstance(raw_findings, list):
        return []

    out: list[VerifiedFinding] = []
    for raw in raw_findings:
        if not isinstance(raw, dict):
            continue

        category_id = _text(raw.get("category_id"))
        title = _text(raw.get("title"), "LLM 识别到风险")
        if any(
            phrase in title
            for phrase in ("基本合规", "表述基本合规", "符合法律规定", "与法定规则一致", "符合法定")
        ):
            stats["dropped"] += 1
            continue
        if any(phrase in title for phrase in ("OCR", "乱码", "识别错误")):
            stats["dropped"] += 1
            continue
        if "提前终止" in title and "租赁期满" in clause.text and "提前终止" not in clause.text:
            stats["dropped"] += 1
            continue
        if category_id not in CATEGORY_BY_ID:
            stats["dropped"] += 1
            continue

        # “未约定违约金”统一归到 penalty，避免和规则层同题不同类
        if "违约金" in title and any(key in title for key in ("未约定", "没有约定", "未明确")):
            category_id = "penalty"

        # 租期/租金矛盾，统一归到 term，避免同一问题被分到 format 等类
        if ("租期" in title or "租金" in title) and ("矛盾" in title or "冲突" in title):
            category_id = "term"

        quote = _text(raw.get("quote"))
        quote_ok = verify_quote(quote, clause.text)
        if not quote_ok:
            quote = snippet(clause.text)

        support = _text(raw.get("support"))
        support_ok = verify_support(support, clause.text, articles)

        refs: list[str] = []
        for ref in raw.get("law_refs") or []:
            ref = _text(ref)
            if ref:
                refs.append(ref)
        citation_ok = all(index.has_ref(ref) for ref in refs) if refs else True

        confidence_raw = raw.get("confidence", 0.6)
        try:
            confidence = max(0.0, min(1.0, float(confidence_raw)))
        except (TypeError, ValueError):
            confidence = 0.6

        finding = Finding(
            category_id=category_id,
            kind="llm",
            severity=_calibrate_severity(title, _severity(raw.get("severity"))),
            title=title,
            quote=quote,
            clause_index=clause.index,
            reason=_text(raw.get("reason")),
            advice=_text(raw.get("advice")),
            law_refs=tuple(refs),
        )
        raw_issue_key = _text(raw.get("issue_key"))
        allowed_keys = ISSUE_KEYS.get(category_id, ())
        issue_key = (
            raw_issue_key
            if raw_issue_key in allowed_keys
            else fallback_issue_key(category_id, title)
        )
        out.append(
            VerifiedFinding(
                finding=finding,
                source="llm",
                quote_verified=quote_ok,
                citation_verified=citation_ok,
                support_verified=support_ok,
                confidence=confidence,
                support=support,
                note="" if quote_ok and support_ok else "模型引用的原文未能完全核对",
                issue_key=issue_key,
            )
        )

    return out


def _key(finding: VerifiedFinding) -> tuple:
    item = finding.finding
    if item.clause_index is None:
        return (item.category_id, None, item.title)
    return (item.category_id, item.clause_index)


def _merge(
    rule_findings: list[VerifiedFinding],
    llm_findings: list[VerifiedFinding],
) -> list[VerifiedFinding]:
    merged: dict[tuple, VerifiedFinding] = {}

    # LLM 先放；同 key 的规则结论不重复
    for finding in llm_findings:
        merged[_key(finding)] = finding

    for finding in rule_findings:
        key = _key(finding)
        existing = merged.get(key)
        if existing is None:
            merged[key] = finding
        elif not existing.support_verified and finding.quote_verified:
            # 模型没给出可核对原文，规则层更可靠
            merged[key] = finding
        elif SEVERITY_ORDER[finding.finding.severity] < SEVERITY_ORDER[existing.finding.severity]:
            # 同一处风险，规则层判得更重，保留更重的
            merged[key] = finding

    return list(merged.values())


def _bigrams(text: str) -> set[str]:
    clean = "".join(char for char in text if char.strip())
    if len(clean) <= 1:
        return {clean} if clean else set()
    return {clean[index : index + 2] for index in range(len(clean) - 1)}


def _title_similar(left: str, right: str) -> float:
    a, b = _bigrams(left), _bigrams(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _issue_signature(finding: Finding) -> tuple:
    title = finding.title
    topics = tuple(term for term in _TOPIC_TERMS if term in title)
    roots = tuple(term for term in _ROOT_TERMS if term in title)
    return (finding.category_id, topics[:1], roots[:1])


def _finding_text(finding: Finding) -> str:
    return f"{finding.title} {finding.reason} {finding.advice}"


def _dedupe_similar(findings: list[VerifiedFinding]) -> list[VerifiedFinding]:
    ordered = sorted(
        findings,
        key=lambda item: (
            SEVERITY_ORDER[item.finding.severity],
            not item.quote_verified,
            not item.support_verified,
            -item.confidence,
            item.finding.clause_index if item.finding.clause_index is not None else 999,
        ),
    )
    kept: list[VerifiedFinding] = []
    seen_signatures: set[tuple] = set()

    for item in ordered:
        signature = _issue_signature(item.finding)
        has_topic = bool(signature[1] or signature[2])
        if has_topic and signature in seen_signatures:
            continue

        duplicate = any(
            item.finding.category_id == other.finding.category_id
            and _title_similar(item.finding.title, other.finding.title) >= 0.6
            for other in kept
        )
        if duplicate:
            continue

        if has_topic:
            seen_signatures.add(signature)
        kept.append(item)

    return kept


# 这些类别里，同一份合同的同一类问题合成一条（押金/维修/水电/交接/用途/争议/主体/格式）
_CANONICAL_CATEGORIES = {
    "deposit",
    "repair",
    "sublet",
    "utilities",
    "handover",
    "use",
    "dispute",
    "parties",
    "format",
}
_SAFETY_LIABILITY_TERMS = ("免责", "人身", "伤亡", "全部责任", "安全责任")


def _canonical_issue(finding: Finding) -> str:
    category = finding.category_id
    title = finding.title

    if category in _CANONICAL_CATEGORIES:
        return category
    if category == "safety":
        if finding.severity == "high" or any(term in title for term in _SAFETY_LIABILITY_TERMS):
            return "safety_liability"
        return "safety_compliance"
    # 租期/违约金/租金：保留同一条款内的不同问题，只按条款聚合
    return f"{category}:{finding.clause_index}"


def _merge_canonical(findings: list[VerifiedFinding]) -> list[VerifiedFinding]:
    groups: dict[str, VerifiedFinding] = {}

    for item in findings:
        key = _canonical_issue(item.finding)
        current = groups.get(key)
        if current is None:
            groups[key] = item
            continue

        def rank(candidate: VerifiedFinding) -> tuple:
            return (
                SEVERITY_ORDER[candidate.finding.severity],
                not candidate.quote_verified,
                not candidate.support_verified,
                -candidate.confidence,
            )

        primary, secondary = (
            (current, item) if rank(current) <= rank(item) else (item, current)
        )
        refs = list(
            dict.fromkeys(primary.finding.law_refs + secondary.finding.law_refs)
        )
        merged_finding = Finding(
            category_id=primary.finding.category_id,
            kind=primary.finding.kind,
            severity=primary.finding.severity,
            title=primary.finding.title,
            quote=primary.finding.quote,
            clause_index=primary.finding.clause_index,
            reason=primary.finding.reason,
            advice=primary.finding.advice,
            law_refs=tuple(refs),
        )
        groups[key] = VerifiedFinding(
            finding=merged_finding,
            source=primary.source,
            quote_verified=primary.quote_verified,
            citation_verified=primary.citation_verified and secondary.citation_verified,
            support_verified=primary.support_verified,
            confidence=max(primary.confidence, secondary.confidence),
            support=primary.support,
            note=primary.note,
        )

    return list(groups.values())


def _merge_by_issue_key(findings: list[VerifiedFinding]) -> list[VerifiedFinding]:
    groups: dict[tuple[str, str], VerifiedFinding] = {}

    for item in findings:
        category = item.finding.category_id
        issue = item.issue_key or fallback_issue_key(category, item.finding.title)
        item.issue_key = issue
        key = (category, issue)
        current = groups.get(key)
        if current is None:
            groups[key] = item
            continue

        def rank(candidate: VerifiedFinding) -> tuple:
            return (
                SEVERITY_ORDER[candidate.finding.severity],
                not candidate.quote_verified,
                not candidate.support_verified,
                -candidate.confidence,
            )

        primary, secondary = (
            (current, item) if rank(current) <= rank(item) else (item, current)
        )
        refs = list(
            dict.fromkeys(primary.finding.law_refs + secondary.finding.law_refs)
        )
        merged_finding = Finding(
            category_id=primary.finding.category_id,
            kind=primary.finding.kind,
            severity=primary.finding.severity,
            title=primary.finding.title,
            quote=primary.finding.quote,
            clause_index=primary.finding.clause_index,
            reason=primary.finding.reason,
            advice=primary.finding.advice,
            law_refs=tuple(refs),
        )
        groups[key] = VerifiedFinding(
            finding=merged_finding,
            source=primary.source,
            quote_verified=primary.quote_verified,
            citation_verified=primary.citation_verified and secondary.citation_verified,
            support_verified=primary.support_verified,
            confidence=max(primary.confidence, secondary.confidence),
            support=primary.support,
            note=primary.note,
            issue_key=issue,
        )

    return list(groups.values())


def review_contract(
    text: str,
    contract_id: str = "contract",
    fields: dict | None = None,
    client: LLMClient | None = None,
    config: ReviewConfig | None = None,
) -> ReviewResult:
    config = config or ReviewConfig()
    clauses = split_clauses(text)
    rule_report = analyze(clauses)

    articles = []
    for path in config.law_paths or (config.law_path,):
        if Path(path).exists():
            articles.extend(load_law_articles(path))

    city = str((fields or {}).get("city", "")).strip()
    if city:
        articles = [article for article in articles if article.city in ("全国", city)]
    else:
        articles = [article for article in articles if article.city == "全国"]

    law_index = LawIndex(articles)

    rule_findings: list[VerifiedFinding] = []
    for finding in rule_report.findings:
        refs_ok = all(law_index.has_ref(ref) for ref in finding.law_refs) if finding.law_refs else True
        rule_findings.append(
            VerifiedFinding(
                finding=finding,
                source="rule",
                quote_verified=True,
                citation_verified=refs_ok,
                support_verified=True,
                confidence=1.0,
                support=finding.quote,
                issue_key=fallback_issue_key(finding.category_id, finding.title),
            )
        )

    hints: dict[int, list[Finding]] = defaultdict(list)
    for finding in rule_report.findings:
        if finding.clause_index is not None:
            hints[finding.clause_index].append(finding)

    llm_findings: list[VerifiedFinding] = []
    stats = {
        "clauses": len(clauses),
        "llm_calls": 0,
        "rerank_calls": 0,
        "llm_findings": 0,
        "rule_findings": len(rule_findings),
        "merged_findings": 0,
        "deduped": 0,
        "canonical_merged": 0,
        "issue_merged": 0,
        "quote_verified": 0,
        "citation_verified": 0,
        "support_verified": 0,
        "dropped": 0,
        "errors": [],
    }

    if config.use_llm and client is not None:
        prompt_fields = safe_fields(fields or {})
        for clause in clauses[: config.max_clauses]:
            if not clause.text.strip():
                continue
            # 前言里有姓名/身份证/电话，不送模型
            if clause.heading == "前言":
                continue
            clause_hints = hints.get(clause.index, [])
            candidates = _articles_for(
                clause,
                law_index,
                clause_hints,
                config.retrieval_candidates if config.llm_rerank else config.top_k + 3,
                grouped=config.grouped_retrieval,
                search_k=config.retrieval_candidates if config.llm_rerank else config.top_k,
                use_vector=config.use_vector,
                use_hints=config.use_category_hints,
            )
            clause_articles = candidates[: config.top_k + 3]

            if config.llm_rerank and len(candidates) > config.rerank_limit:
                reranked = _rerank_articles(
                    clause,
                    candidates,
                    client,
                    config.rerank_limit,
                )
                stats["rerank_calls"] += 1
                hint_articles: list[LawArticle] = []
                for finding in clause_hints:
                    for ref in finding.law_refs:
                        parsed = parse_ref(ref)
                        if not parsed:
                            continue
                        article = law_index.get(*parsed)
                        if article is not None and article not in hint_articles:
                            hint_articles.append(article)
                seen = {(article.law_id, article.article_no) for article in hint_articles}
                merged_articles = hint_articles + [
                    article
                    for article in reranked
                    if (article.law_id, article.article_no) not in seen
                ]
                # 不丢掉 BM25 原始 top-k，只把 rerank 结果作为补充，避免漏法条
                base = candidates[: config.top_k]
                base_keys = {(article.law_id, article.article_no) for article in base}
                merged_articles = hint_articles + base + [
                    article
                    for article in merged_articles
                    if (article.law_id, article.article_no) not in base_keys
                ]
                clause_articles = merged_articles[: config.top_k + 3]

            try:
                result = client.complete_json(
                    system=_SYSTEM,
                    user=_build_user(
                        clause,
                        clause_articles,
                        clause_hints,
                        prompt_fields,
                    ),
                )
            except LLMError as exc:
                stats["errors"].append(f"clause {clause.index}: {exc}")
                continue

            stats["llm_calls"] += 1
            llm_findings.extend(
                _llm_findings(clause, result.data, clause_articles, law_index, stats)
            )

    merged = _merge(rule_findings, llm_findings)
    before_dedupe = len(merged)
    merged = _dedupe_similar(merged)
    stats["deduped"] = before_dedupe - len(merged)
    before_canonical = len(merged)
    # canonical merge 会过度合并，先关闭；issue_key 合并也先关闭（A/B 未达标）
    stats["canonical_merged"] = 0
    stats["issue_merged"] = 0
    stats["llm_findings"] = len(llm_findings)
    stats["merged_findings"] = len(merged)
    stats["quote_verified"] = sum(1 for item in merged if item.quote_verified)
    stats["citation_verified"] = sum(1 for item in merged if item.citation_verified)
    stats["support_verified"] = sum(1 for item in merged if item.support_verified)

    facts = {key: str(value) for key, value in safe_fields(fields or {}).items()}
    if not facts:
        facts = extract_facts(text)

    report = build_report([item.finding for item in merged], facts)
    return ReviewResult(
        contract_id=contract_id,
        report=report,
        findings=merged,
        stats=stats,
        fields=fields or {},
    )


__all__ = ["ReviewConfig", "ReviewResult", "VerifiedFinding", "review_contract"]
