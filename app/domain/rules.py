"""确定性规则层。

这里只做「不依赖大模型也能判断」的事：
- 某一类条款是否缺失
- 金额/期限/比例是否越界
- 明显的单方条款、加价条款、自动续租

语义层面的判断（这条到底算不算风险、对用户影响多大）交给下一层的 LLM。
这样做的原因：缺失检测和数值计算必须可复现、可测试，不能每次让模型自由发挥。
"""

from __future__ import annotations

import re

from ..parsing.segmenter import Clause
from .report import Finding, Report, build_report
from .taxonomy import CATEGORIES, CATEGORY_BY_ID, Severity

_CN_DIGITS = {
    "零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}


def _to_number(raw: str) -> float:
    raw = raw.strip()
    try:
        return float(raw)
    except ValueError:
        pass

    if raw == "十":
        return 10.0
    if "十" in raw:
        left, _, right = raw.partition("十")
        tens = _CN_DIGITS.get(left, 1) if left else 1
        ones = _CN_DIGITS.get(right, 0) if right else 0
        return float(tens * 10 + ones)

    total = 0
    for char in raw:
        if char not in _CN_DIGITS:
            return 0.0
        total = total * 10 + _CN_DIGITS[char]
    return float(total)


def _snippet(text: str, limit: int = 160) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit] + "…"


def _finding(
    category_id: str,
    kind: str,
    severity: Severity,
    title: str,
    clause: Clause | None = None,
    *,
    reason: str = "",
    advice: str = "",
    law_refs: tuple[str, ...] = (),
) -> Finding:
    return Finding(
        category_id=category_id,
        kind=kind,
        severity=severity,
        title=title,
        quote=_snippet(clause.text) if clause else "",
        clause_index=clause.index if clause else None,
        reason=reason,
        advice=advice,
        law_refs=law_refs,
    )


# ---------------------------------------------------------------------------
# 单条检查
# ---------------------------------------------------------------------------

def _check_parties(clause: Clause) -> list[Finding]:
    text = clause.text
    if "委托" in text and ("另行提供" in text or "授权" not in text):
        return [
            _finding(
                "parties", "risky", "high",
                "代理人/二房东的授权文件没有随合同提供",
                clause,
                reason="合同里出现「受委托出租」，但没有附产权人的授权委托书或转租同意书。签约后再补，往往就补不出来了。",
                advice="签约前要求出示：①产权证复印件；②产权人身份证复印件；③授权委托书（写明可转租）；④产权人本人手机号，当面或视频核实。",
                law_refs=("民法典第716条",),
            )
        ]
    return []


def _check_deposit(clause: Clause) -> list[Finding]:
    text = clause.text
    if "押金" not in text and "保证金" not in text:
        return []

    out: list[Finding] = []

    if re.search(r"(以|由)\s*(甲方|出租人).{0,10}(认定|决定|判断)", text):
        out.append(_finding(
            "deposit", "risky", "high",
            "押金扣减由甲方单方认定",
            clause,
            reason="「以甲方认定为准」等于把押金扣多少的决定权完全交给对方，退租时极易被随意扣款。",
            advice="改为：扣减项目须双方现场确认并签字，附维修发票/报价单；有争议时共同委托第三方核价。",
            law_refs=("民法典第585条",),
        ))

    match = re.search(r"(\d{1,3})\s*(?:个)?(?:工作日|日|天)\s*内.{0,12}(?:退还|返还)", text)
    if match:
        days = int(match.group(1))
        if days > 15:
            out.append(_finding(
                "deposit", "risky", "medium",
                f"押金退还期限过长（{days}天）",
                clause,
                reason=f"约定{days}天内退还，远超常见的一周左右；退租后拖着不退是押金纠纷最常见的情形。",
                advice="建议改为「验收合格后 7 个工作日内退还」，并约定逾期按日支付违约金。",
            ))

    match = re.search(r"(?:押金|保证金).{0,24}?([一二三四五六七八九十两\d]+(?:\.\d+)?)\s*个月", text)
    if match:
        months = _to_number(match.group(1))
        if months > 2:
            out.append(_finding(
                "deposit", "risky", "medium",
                f"押金约相当于 {months:g} 个月租金",
                clause,
                reason="押金过高会放大退租时的谈判劣势，也占用现金流。",
                advice="争取压到 1 个月租金；押金越高，越要把扣减条件和退还时限写清楚。",
            ))

    # 写了“退还”，但没写几天内退：这是押金纠纷最高频的坑
    if (
        "押金" in text
        and "退还" in text
        and not re.search(r"\d+\s*(?:个)?(?:工作日|日|天)\s*内", text)
        and not any("退还" in finding.title for finding in out)
    ):
        out.append(_finding(
            "deposit", "risky", "medium",
            "押金退还没有明确时限",
            clause,
            reason="只写“验收无误后退还”，没有写验收后几天内退；退租时容易被拖着，维权成本高。",
            advice="改为：交接验收后 3–7 个工作日内退还；逾期按日支付违约金。",
            law_refs=("民法典第585条",),
        ))

    return out


def _check_rent(clause: Clause) -> list[Finding]:
    text = clause.text
    out: list[Finding] = []

    if re.search(r"(有权|可以|可)\s*.{0,14}(调整|上调|提高|变更)\s*.{0,8}租金", text):
        out.append(_finding(
            "rent", "risky", "high",
            "甲方可单方调整租金",
            clause,
            reason="「有权根据市场情况调整」意味着租期内租金不受锁定，你的预算随时可能被打乱。",
            advice="改为「租期内租金不变；续租时双方协商，涨幅不超过 X% 或参考同小区成交价」。",
            law_refs=("民法典第721条",),
        ))

    match = re.search(r"逾期.{0,12}(?:按日|每日).{0,8}(\d+(?:\.\d+)?)\s*%", text)
    if match and float(match.group(1)) > 0.5:
        out.append(_finding(
            "rent", "risky", "medium",
            f"逾期违约金偏高（每日 {match.group(1)}%）",
            clause,
            reason="按日千分之五以上，年化超过 180%，明显高于常见水平。",
            advice="建议改为「每日万分之五」，并设置违约金上限。",
            law_refs=("民法典第585条",),
        ))

    return out


def _check_term(clause: Clause) -> list[Finding]:
    text = clause.text
    if re.search(r"(视为|自动).{0,10}(续租|续期)|未.{0,8}(提出|书面).{0,10}异议.{0,12}(续租|续期)", text):
        return [
            _finding(
                "term", "risky", "medium",
                "自动续租条款",
                clause,
                reason="「未提出异议视为续租」会让你在忘记表态时被动续约一年，想走反而可能构成违约。",
                advice="改为「期满前 30 日双方书面确认是否续租；未确认的，合同到期终止」。",
                law_refs=("民法典第734条",),
            )
        ]
    return []


def _check_penalty(clause: Clause) -> list[Finding]:
    text = clause.text
    if "违约金" not in text:
        # 提前终止/解除，但没有约定违约金或赔偿
        has_termination = bool(
            re.search(r"(提前|中途).{0,8}(终止|解除|退租)", text)
            or re.search(r"(任何一方|双方).{0,12}(终止|解除)", text)
        )
        has_notice = bool(re.search(r"提前.{0,8}(通知|告知)", text))
        has_compensation = any(key in text for key in ("赔偿", "押金不退", "不予退还"))
        if has_termination and has_notice and not has_compensation:
            return [
                _finding(
                    "penalty", "risky", "medium",
                    "提前终止没有约定违约金/赔偿",
                    clause,
                    reason="双方都可以提前通知终止，但没有约定违约金或赔偿；房东可据此让租客搬走，租客的搬家成本无人承担。",
                    advice="改为：提前终止须提前 30 日书面通知；无正当理由的支付 1 个月租金作为违约金；或至少约定房东收回自住时补偿搬家费。",
                    law_refs=("民法典第562条", "民法典第585条"),
                )
            ]
        return []

    out: list[Finding] = []

    one_sided = "乙方" in text and ("无需承担" in text or "不承担" in text or "甲方" not in text)
    if one_sided:
        out.append(_finding(
            "penalty", "risky", "high",
            "违约金/解除责任明显不对等",
            clause,
            reason="只约定租客违约赔钱，房东提前收房却「无需承担违约责任」，这是典型的单向条款。",
            advice="改为双向对等：任何一方提前解约，均提前 30 日通知，并支付 1 个月租金作为违约金。",
            law_refs=("民法典第585条", "民法典第562条"),
        ))

    if not one_sided:
        months = [
            _to_number(m.group(1))
            for m in re.finditer(r"([一二三四五六七八九十两\d]+(?:\.\d+)?)\s*个月", text)
        ]
        top = max(months, default=0)
        if top >= 3:
            out.append(_finding(
                "penalty", "risky", "high",
                f"违约金约相当于 {top:g} 个月租金",
                clause,
                reason="三个月以上租金的违约金，明显高于常见的一个月水平，可主张过高并要求调整。",
                advice="争取降到 1 个月租金，并写明「以实际损失为限」。",
                law_refs=("民法典第585条",),
            ))

    return out


def _check_repair(clause: Clause) -> list[Finding]:
    text = clause.text
    if "维修" not in text and "修缮" not in text:
        return []

    shifted = bool(
        re.search(r"(维修|修缮).{0,10}(由|归)\s*(乙方|承租人)", text)
        or re.search(r"(乙方|承租人).{0,12}(承担|负责).{0,10}(维修|修缮)", text)
    )
    if not shifted:
        return []

    has_tenant_fault = any(key in text for key in ("使用不当", "人为损坏", "人为损害"))
    has_natural_landlord = bool(
        re.search(r"(自然损坏|自然损耗|自然老化).{0,20}(甲方|出租人)", text)
        or re.search(r"(甲方|出租人).{0,20}(自然损坏|自然损耗|自然老化)", text)
    )

    # 既写人为损坏归租客，又写自然损坏归房东：责任已拆分，不再报
    if has_tenant_fault and has_natural_landlord:
        return []

    # 只写“使用不当/人为损坏”归租客：不是整体转嫁，但自然老化没约定
    if has_tenant_fault:
        return [
            _finding(
                "repair", "risky", "medium",
                "维修责任只覆盖人为损坏，自然老化未约定",
                clause,
                reason="条款只写“使用不当/人为损坏”由租客维修，自然老化、设备正常损耗没有约定；退租或家电老化时容易争议。",
                advice="补充：自然老化、设备正常损耗及非乙方原因导致的故障由甲方维修或更换；乙方仅承担使用不当/人为损坏。",
                law_refs=("民法典第712条",),
            )
        ]

    return [
        _finding(
            "repair", "risky", "high",
            "维修责任整体转给租客",
            clause,
            reason="把房屋和家电的维修全部推给租客，空调、热水器、水管老化都要你出钱，实际租金被显著抬高。",
            advice="改为：自然损坏及设备老化由甲方维修并承担费用；乙方人为损坏由乙方承担；大修超过 3 日应减免租金。",
            law_refs=("民法典第712条", "民法典第713条"),
        )
    ]


def _check_utilities(clause: Clause) -> list[Finding]:
    text = clause.text
    hits: list[str] = []

    match = re.search(r"电费.{0,12}?(\d+(?:\.\d+)?)\s*元\s*/\s*度", text)
    if match and float(match.group(1)) > 1.2:
        hits.append(f"电费 {match.group(1)} 元/度")

    match = re.search(r"水费.{0,12}?(\d+(?:\.\d+)?)\s*元\s*/\s*吨", text)
    if match and float(match.group(1)) > 5:
        hits.append(f"水费 {match.group(1)} 元/吨")

    if hits:
        return [
            _finding(
                "utilities", "risky", "medium",
                f"水电费高于官方价格（{'、'.join(hits)}）",
                clause,
                reason="房东按高于官方阶梯价的标准收取，属于变相加租，长期住下来差距不小。",
                advice="改为按供水/供电部门账单实报实销，租客有权查看原始账单；拒绝「固定单价」。",
                law_refs=("价格法第12条",),
            )
        ]
    return []


def _check_dispute(clause: Clause) -> list[Finding]:
    text = clause.text
    if re.search(r"(甲方|出租人)\s*(所在地|住所地).{0,10}(法院|人民法院)", text):
        return [
            _finding(
                "dispute", "risky", "medium",
                "管辖法院约定在甲方所在地",
                clause,
                reason="一旦打官司，你要跑到对方所在地起诉，时间和交通成本会劝退大多数租客。",
                advice="改为「房屋所在地人民法院」，并写明送达地址和电子送达方式。",
                law_refs=("民事诉讼法第35条",),
            )
        ]
    return []


def _check_format(clause: Clause) -> list[Finding]:
    text = clause.text
    if "最终解释权" in text:
        return [
            _finding(
                "format", "risky", "medium",
                "「最终解释权归甲方」条款",
                clause,
                reason="这类条款排除了对方的主要权利，属于典型的无效格式条款，但签约时仍会被拿来压你。",
                advice="直接删除；如对方坚持，至少改为「双方协商解释，争议按法律规定处理」。",
                law_refs=("民法典第496条", "民法典第497条", "民法典第498条"),
            )
        ]
    return []


CHECKS = (
    _check_parties,
    _check_deposit,
    _check_rent,
    _check_term,
    _check_penalty,
    _check_repair,
    _check_utilities,
    _check_dispute,
    _check_format,
)


# ---------------------------------------------------------------------------
# 全文级检查
# ---------------------------------------------------------------------------

def _global_checks(text: str) -> list[Finding]:
    out: list[Finding] = []

    if not any(
        keyword in text
        for keyword in (
            "交接清单",
            "物品清单",
            "交割清单",
            "设施清单",
            "水电读数",
            "水电底数",
            "电表底数",
            "水表底数",
            "燃气底数",
            "交接时确认",
            "房屋现状",
            "交房确认",
            "照片",
        )
    ):
        out.append(_finding(
            "handover", "note", "high",
            "缺少交接清单/房屋现状记录",
            reason="合同里只有“验收”字样，但没有交接清单、家电清单或水电读数；退租时押金扣减很容易变成各说各话。",
            advice="签约当天做交接清单 + 全屋照片/视频 + 水电燃气读数，双方签字；退租按同一份清单验收。",
            law_refs=("民法典第708条", "民法典第733条"),
        ))

    if "备案" not in text:
        out.append(_finding(
            "safety", "note", "low",
            "未约定租赁备案",
            reason="租赁备案不影响合同效力，但办居住证、子女入学、提取公积金时常常要用。",
            advice="签约后 30 日内和房东一起做租赁备案；合同里写明房东配合义务。",
            law_refs=("民法典第706条",),
        ))

    if ("合法拥有" in text or "产权" in text) and not any(
        keyword in text for keyword in ("房产证", "不动产权证", "产权证", "授权委托", "转租同意")
    ):
        out.append(_finding(
            "parties", "note", "low",
            "未附产权证/授权文件，签约前需核验",
            reason="合同只写甲方“合法拥有”房屋，但没有附产权证、授权委托书或转租同意；签约前不核验，遇到二房东/代理人就容易出事。",
            advice="签约前查看：①不动产权证；②产权人身份证；③如为代理人/二房东，授权委托书 + 转租同意书。",
            law_refs=("民法典第703条", "民法典第716条"),
        ))

    if "维修" in text and not any(
        keyword in text for keyword in ("小时内", "日内", "及时", "响应", "报修")
    ):
        out.append(_finding(
            "repair", "note", "low",
            "未约定维修响应时限",
            reason="只写甲方保证使用安全，没有约定报修后多久响应/维修；漏水、断电等急修时容易拖。",
            advice="补充：甲方应在接到报修后 24 小时内响应、72 小时内修复；逾期乙方可自行维修并从租金中扣除。",
            law_refs=("民法典第713条",),
        ))

    if "消防" not in text and "甲醛" not in text:
        out.append(_finding(
            "safety", "note", "low",
            "未约定消防/空气质量责任",
            reason="群租房、新装修房的消防与甲醛风险，出事时很难追责。",
            advice="要求房东提供消防验收/燃气安检凭证；新装修房建议先做甲醛检测再入住。",
            law_refs=("民法典第731条",),
        ))

    return out


def _dedupe(findings: list[Finding]) -> list[Finding]:
    seen: set[tuple[str, str, int | None]] = set()
    unique: list[Finding] = []
    for finding in findings:
        key = (finding.category_id, finding.title, finding.clause_index)
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    return unique


def _drop_generic_handover(findings: list[Finding]) -> list[Finding]:
    """有“交接清单”专项检查时，不再保留泛泛的“缺少交付与验收”。"""
    has_specific = any(
        finding.category_id == "handover" and "交接清单" in finding.title
        for finding in findings
    )
    if not has_specific:
        return findings
    return [
        finding
        for finding in findings
        if not (finding.category_id == "handover" and finding.kind == "missing")
    ]


def _drop_global_safety_if_missing(findings: list[Finding]) -> list[Finding]:
    """已经有“缺少安全与合规”时，不再叠加消防/备案两条低风险提示。"""
    has_missing = any(
        finding.category_id == "safety" and finding.kind == "missing"
        for finding in findings
    )
    if not has_missing:
        return findings
    return [
        finding
        for finding in findings
        if not (finding.category_id == "safety" and finding.kind == "note")
    ]


# ---------------------------------------------------------------------------
# 事实提取与入口
# ---------------------------------------------------------------------------

def extract_facts(text: str) -> dict[str, str]:
    facts: dict[str, str] = {}

    rent = re.search(r"(?:月租金|租金)\s*(?:为|是)?\s*(?:人民币)?\s*([\d,]+)\s*元", text)
    deposit = re.search(r"押金\s*(?:为|是)?\s*(?:人民币)?\s*([\d,]+)\s*元", text)
    term = re.search(r"租期(?:限)?\s*(?:为)?\s*([一二三四五六七八九十两\d]+)\s*(个月|年)", text)

    rent_value: int | None = None
    deposit_value: int | None = None

    if rent:
        rent_value = int(rent.group(1).replace(",", ""))
        facts["月租金"] = f"{rent_value} 元"
    if deposit:
        deposit_value = int(deposit.group(1).replace(",", ""))
        facts["押金"] = f"{deposit_value} 元"
    if rent_value and deposit_value:
        facts["押金倍数"] = f"{deposit_value / rent_value:.1f} 个月"
    if term:
        facts["租期"] = f"{term.group(1)} {term.group(2)}"

    return facts


def analyze(clauses: list[Clause]) -> Report:
    text = "\n".join(clause.text for clause in clauses)
    findings: list[Finding] = []

    # 1) 缺失条款
    for category in CATEGORIES:
        matched = [
            clause for clause in clauses
            if any(keyword in clause.text for keyword in category.keywords)
        ]
        if matched or not category.required:
            continue
        findings.append(Finding(
            category_id=category.id,
            kind="missing",
            severity=category.missing_severity,
            title=f"缺少「{category.name}」相关约定",
            reason="合同里没有找到这一类条款。没有约定不等于没有风险，出事时双方只能各说各话。",
            advice=category.advice,
            law_refs=category.law_refs,
        ))

    # 2) 逐条风险
    for clause in clauses:
        for check in CHECKS:
            findings.extend(check(clause))

    # 3) 全文级提示
    findings.extend(_global_checks(text))

    findings = _dedupe(findings)
    findings = _drop_generic_handover(findings)
    findings = _drop_global_safety_if_missing(findings)
    return build_report(findings, extract_facts(text))


__all__ = ["analyze", "extract_facts", "CATEGORY_BY_ID"]
