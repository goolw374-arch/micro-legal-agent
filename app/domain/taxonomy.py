"""租房合同风险分类体系（v0.1）。

设计原则
--------
1. 这里是「确定性知识」：分类、关键词、必备条款、严重度、建议、法条引用。
2. LLM 负责语义判断（这一条到底在说什么）；这里负责可复现的缺失检测与数值规则。
3. 新增一类风险 = 新增一个 Category + 可选一条 check，不需要改 Agent 编排。

注意：法条引用只作为「提示」，正式产品需由法务/律师复核，并标注当地地方性规定。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Severity = Literal["high", "medium", "low"]

SEVERITY_LABEL: dict[Severity, str] = {"high": "高", "medium": "中", "low": "低"}
SEVERITY_WEIGHT: dict[Severity, float] = {"high": 8, "medium": 3, "low": 1}
SEVERITY_ORDER: dict[Severity, int] = {"high": 0, "medium": 1, "low": 2}


@dataclass(frozen=True)
class Category:
    """一类合同风险。

    keywords 用于「这一条在讲什么」的粗匹配；真正的语义判断交给 LLM。
    required=True 表示合同里没有这一类约定，本身就是风险（缺失条款）。
    """

    id: str
    name: str
    keywords: tuple[str, ...]
    required: bool = True
    missing_severity: Severity = "medium"
    advice: str = ""
    law_refs: tuple[str, ...] = ()


CATEGORIES: tuple[Category, ...] = (
    Category(
        id="parties",
        name="出租主体与房屋权属",
        keywords=(
            "出租人", "甲方", "产权", "房产证", "不动产权", "所有权",
            "委托", "转租", "二房东", "共有人",
        ),
        missing_severity="high",
        advice=(
            "核对出租人身份证与不动产权证；二房东必须出示产权人的授权委托书和转租同意书；"
            "共有房屋需共有人书面同意。"
        ),
        law_refs=("民法典第703条", "民法典第716条"),
    ),
    Category(
        id="deposit",
        name="押金",
        keywords=("押金", "保证金"),
        missing_severity="high",
        advice=(
            "写明押金金额、扣减情形、退还时限（建议不超过7个工作日）和逾期责任；"
            "拒绝「以甲方认定为准」这类单方裁量条款。"
        ),
        law_refs=("民法典第704条", "民法典第585条"),
    ),
    Category(
        id="rent",
        name="租金与支付",
        keywords=("租金", "月租", "支付", "逾期", "涨租", "调整租金"),
        missing_severity="high",
        advice=(
            "写明金额、支付日、支付方式、逾期违约金上限；涨租必须双方协商一致并书面确认。"
        ),
        law_refs=("民法典第721条", "民法典第722条"),
    ),
    Category(
        id="term",
        name="租期与续租",
        keywords=("租期", "租赁期限", "续租", "优先承租", "期限"),
        missing_severity="high",
        advice=(
            "写明起止日期；续租应双方协商，避免「未提出异议视为续租」；可约定同等条件下的优先承租权。"
        ),
        law_refs=("民法典第705条", "民法典第734条"),
    ),
    Category(
        id="penalty",
        name="违约金与解除",
        keywords=("违约金", "解除", "终止", "提前退租", "提前终止", "提前收回", "违约责任"),
        missing_severity="high",
        advice=(
            "违约金应当对等，建议不超过1个月租金；提前解约要约定通知期，并写明双方各自的责任。"
        ),
        law_refs=("民法典第585条", "民法典第562条"),
    ),
    Category(
        id="repair",
        name="维修责任",
        keywords=("维修", "修缮", "损坏", "家电"),
        missing_severity="high",
        advice=(
            "自然损坏由出租人维修；人为损坏由承租人承担；大修期间的租金减免或解约权要写明。"
        ),
        law_refs=("民法典第712条", "民法典第713条"),
    ),
    Category(
        id="utilities",
        name="费用承担",
        keywords=("水费", "电费", "燃气", "物业", "取暖", "网络", "卫生费", "公摊", "水、电", "水电", "水电气"),
        missing_severity="medium",
        advice=(
            "列明各项费用的承担方和计价方式；水电应按官方价格结算，拒绝房东加价。"
        ),
        law_refs=("民法典第704条", "价格法第12条"),
    ),
    Category(
        id="sublet",
        name="转租与合租",
        keywords=("转租", "合租", "共同居住", "室友", "共同承租人"),
        missing_severity="medium",
        advice=(
            "写明是否允许转租/合租、室友变更流程、共同承租人的连带责任。"
        ),
        law_refs=("民法典第716条", "民法典第718条"),
    ),
    Category(
        id="handover",
        name="交付与验收",
        keywords=("交接", "验收", "交接清单", "房屋现状", "物品清单", "水电读数"),
        missing_severity="high",
        advice=(
            "签约时做交接清单 + 全屋照片 + 水电读数，双方签字；退租时按同一份清单验收。"
        ),
        law_refs=("民法典第708条", "民法典第733条"),
    ),
    Category(
        id="use",
        name="使用限制",
        keywords=("群租", "隔断", "商用", "经营", "养宠", "装修", "改变结构"),
        required=False,
        missing_severity="low",
        advice="明确使用用途和禁止事项；不得群租、隔断、擅自改变房屋结构。",
        law_refs=("民法典第709条", "民法典第711条"),
    ),
    Category(
        id="safety",
        name="安全与合规",
        keywords=("消防", "燃气", "甲醛", "违建", "备案", "安全"),
        missing_severity="medium",
        advice=(
            "确认房屋无违建、消防合规、甲醛达标；办理租赁备案；燃气设备做安全检查。"
        ),
        law_refs=("民法典第706条", "民法典第731条"),
    ),
    Category(
        id="dispute",
        name="争议解决",
        keywords=("争议", "管辖", "法院", "仲裁", "送达"),
        missing_severity="medium",
        advice="管辖法院建议约定在房屋所在地；写明送达地址和通知方式。",
        law_refs=("民事诉讼法第35条",),
    ),
    Category(
        id="privacy",
        name="个人信息",
        keywords=("身份证", "人脸", "个人信息", "隐私", "信息使用"),
        required=False,
        missing_severity="low",
        advice="限定身份证/人脸信息的使用目的和保存期限，不得用于无关用途。",
        law_refs=("个人信息保护法第6条", "个人信息保护法第13条"),
    ),
    Category(
        id="format",
        name="格式条款",
        keywords=("最终解释权", "格式条款", "单方", "视为", "自动续期"),
        required=False,
        missing_severity="low",
        advice="删除「最终解释权归甲方」等无效条款；格式条款应显著提示并说明。",
        law_refs=("民法典第496条", "民法典第497条", "民法典第498条"),
    ),
)

CATEGORY_BY_ID: dict[str, Category] = {c.id: c for c in CATEGORIES}

# LLM 必须输出的标准问题 key；同一 (category_id, issue_key) 只保留一条
ISSUE_KEYS: dict[str, tuple[str, ...]] = {
    "parties": ("parties_ownership", "parties_identity"),
    "deposit": ("deposit_amount", "deposit_timeline", "deposit_deduction"),
    "rent": ("rent_amount", "rent_payment", "rent_late", "rent_adjustment"),
    "term": ("term_duration", "term_early_termination", "term_priority", "term_termination"),
    "penalty": ("penalty_early", "penalty_late", "penalty_trigger", "penalty_deposit"),
    "repair": ("repair_scope", "repair_timeline", "repair_cost"),
    "utilities": ("utilities_standard", "utilities_allocation"),
    "sublet": ("sublet_authorization", "sublet_restriction"),
    "handover": ("handover_checklist", "handover_cleaning"),
    "use": ("use_purpose", "use_alteration", "use_info"),
    "safety": ("safety_liability", "safety_compliance"),
    "dispute": ("dispute_resolution",),
    "privacy": ("privacy_scope",),
    "format": ("format_liability", "format_interpretation"),
}

_ISSUE_KEYWORDS: dict[tuple[str, str], tuple[str, ...]] = {
    ("deposit", "deposit_timeline"): ("退还", "返还", "时限", "时间"),
    ("deposit", "deposit_amount"): ("金额", "数额", "多少"),
    ("deposit", "deposit_deduction"): ("扣减", "扣除", "扣费", "不退"),
    ("repair", "repair_timeline"): ("时限", "响应", "拖延", "及时"),
    ("repair", "repair_cost"): ("费用", "换锁", "钥匙", "锁具"),
    ("repair", "repair_scope"): ("维修", "修缮", "老化", "损坏", "责任"),
    ("utilities", "utilities_standard"): ("单价", "计价", "标准", "凭证", "抄表", "读数"),
    ("utilities", "utilities_allocation"): ("承担", "平摊", "分摊", "谁付"),
    ("sublet", "sublet_authorization"): ("房东", "产权", "授权", "同意", "二房东"),
    ("sublet", "sublet_restriction"): ("限制", "乙方", "丙方", "转予", "转借"),
    ("handover", "handover_checklist"): ("清单", "设施", "底数", "读数", "现状", "数量"),
    ("handover", "handover_cleaning"): ("清洁费", "扣费", "扣除"),
    ("use", "use_info"): ("面积", "门牌", "权属", "坐落", "基本情况"),
    ("use", "use_alteration"): ("装修", "结构", "改动", "线路", "承重"),
    ("use", "use_purpose"): ("用途", "群租", "人数", "经营"),
    ("safety", "safety_liability"): ("免责", "人身", "伤亡", "全部责任", "安全责任"),
    ("term", "term_early_termination"): ("提前", "退租", "终止"),
    ("term", "term_priority"): ("优先", "续租"),
    ("term", "term_duration"): ("期限", "租期"),
    ("penalty", "penalty_early"): ("提前", "退租"),
    ("penalty", "penalty_late"): ("逾期", "欠租"),
    ("penalty", "penalty_trigger"): ("触发", "指向", "未列明", "条件"),
    ("penalty", "penalty_deposit"): ("押金",),
    ("rent", "rent_payment"): ("支付", "日期", "方式"),
    ("rent", "rent_late"): ("逾期", "欠租"),
    ("rent", "rent_adjustment"): ("涨租", "调整"),
    ("rent", "rent_amount"): ("金额", "数额"),
    ("parties", "parties_ownership"): ("产权", "权属", "授权", "二房东"),
    ("parties", "parties_identity"): ("身份", "联系", "主体", "联系人"),
    ("format", "format_liability"): ("免责", "人身", "责任"),
    ("format", "format_interpretation"): ("解释", "格式", "单方"),
}


def fallback_issue_key(category: str, title: str) -> str:
    """模型没给 issue_key 时，按标题关键词兜底。"""
    keys = ISSUE_KEYS.get(category, ())
    for key in keys:
        if any(word in title for word in _ISSUE_KEYWORDS.get((category, key), ())):
            return key
    return keys[0] if keys else "other"

# 分类 → 最相关法条（人工 curated，用于“按类别分组检索”的第一层）
# 格式：law_id:article_no；全部 needs_review，后续由法务复核。
CATEGORY_LAW_HINTS: dict[str, tuple[str, ...]] = {
    "parties": ("civil_code:703", "civil_code:716"),
    "deposit": ("civil_code:704", "civil_code:733", "housing_rental_regulation_2025:10"),
    "rent": ("civil_code:704", "civil_code:721", "civil_code:722", "civil_code:562"),
    "term": ("civil_code:705", "civil_code:734"),
    "penalty": ("civil_code:585", "civil_code:562"),
    "repair": ("civil_code:712", "civil_code:713"),
    "utilities": ("civil_code:704",),
    "sublet": ("civil_code:716", "civil_code:718"),
    "handover": ("civil_code:708", "civil_code:733"),
    "use": ("civil_code:708", "civil_code:709", "civil_code:711"),
    "safety": ("civil_code:731", "housing_rental_regulation_2025:7", "housing_rental_regulation_2025:8"),
    "dispute": ("housing_rental_regulation_2025:35",),
    "format": ("civil_code:496", "civil_code:497", "civil_code:498", "civil_code:506"),
}


def classify_categories(text: str, limit: int = 4) -> list[Category]:
    """粗分类：按关键词判断这一条可能涉及哪些风险类别。

    只用于“分组检索”，不是最终判断；最终 category_id 仍由规则/LLM 决定。
    """
    matched = [
        category
        for category in CATEGORIES
        if any(keyword in text for keyword in category.keywords)
    ]
    return matched[:limit]
