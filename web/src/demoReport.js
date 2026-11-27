export const DEMO_REPORT = {
  "contract_id": "c001_gz_1page",
  "report": {
    "score": 76,
    "grade": "B",
    "counts": {
      "high": 1,
      "medium": 4,
      "low": 4
    },
    "facts": {
      "contract_id": "c001",
      "city": "广州",
      "type": "短租 / 整租",
      "rent_monthly": "1500",
      "deposit": "1500",
      "deposit_months": "1",
      "initial_payment": "4500",
      "lease_start": "2026-04-20",
      "lease_end": "2026-07-19",
      "lease_months": "3",
      "source": "manual transcript + zoomed image check",
      "verified": "True",
      "needs_review": "False",
      "confirmed_at": "2026-11-26",
      "confirmed_by": "user",
      "notes": "用户已确认。OCR 曾把月租识别成 0、总计 400、结束日期缺月份；以本文件为准。"
    },
    "top_actions": [
      "签约当天做交接清单 + 全屋照片/视频 + 水电燃气读数，双方签字；退租按同一份清单验收。"
    ],
    "findings": [
      {
        "category_id": "handover",
        "category_name": "交付与验收",
        "kind": "note",
        "severity": "high",
        "severity_label": "高",
        "title": "缺少交接清单/房屋现状记录",
        "quote": "",
        "clause_index": null,
        "reason": "合同里只有“验收”字样，但没有交接清单、家电清单或水电读数；退租时押金扣减很容易变成各说各话。",
        "advice": "签约当天做交接清单 + 全屋照片/视频 + 水电燃气读数，双方签字；退租按同一份清单验收。",
        "law_refs": [
          "民法典第708条",
          "民法典第733条"
        ]
      },
      {
        "category_id": "deposit",
        "category_name": "押金",
        "kind": "llm",
        "severity": "medium",
        "severity_label": "中",
        "title": "押金退还缺少明确时限",
        "quote": "房屋终止租赁，甲方验收无误后，将押金退还乙方，不计利息。",
        "clause_index": 2,
        "reason": "条款仅约定验收无误后退还押金，未约定具体退还期限，乙方难以据此主张逾期责任，押金被拖延返还的风险较高。",
        "advice": "改为：交接验收无误后 3–7 个工作日内退还押金；逾期按日支付违约金。",
        "law_refs": []
      },
      {
        "category_id": "penalty",
        "category_name": "违约金与解除",
        "kind": "llm",
        "severity": "medium",
        "severity_label": "中",
        "title": "提前终止未约定违约金或赔偿标准",
        "quote": "租赁期间任何一方基于正当合理理由提出终止合同，须提前1个月告知对方，甲方不得拒绝退还乙方押金。",
        "clause_index": 2,
        "reason": "条款只要求提前1个月告知并退还押金，未约定提前终止的违约金或损失赔偿标准，也未界定“正当合理理由”，双方对提前解约的代价缺乏可预期性。",
        "advice": "改为：提前终止须提前30日书面通知；无正当理由的支付1个月租金作为违约金；或至少约定房东收回自住时补偿搬家费。",
        "law_refs": []
      },
      {
        "category_id": "repair",
        "category_name": "维修责任",
        "kind": "llm",
        "severity": "medium",
        "severity_label": "中",
        "title": "维修责任仅覆盖人为损坏，自然老化未约定由甲方承担",
        "quote": "如乙方因使用不当造成房屋及设施损坏的，尤其是冰箱、洗衣机、热水器、空调等重要家电，乙方自费负责维修。",
        "clause_index": 3,
        "reason": "条款只约定乙方因使用不当造成损坏时自费维修，未约定自然老化、设备正常损耗及非乙方原因故障的维修责任。依据民法典第712条，出租人应当履行租赁物的维修义务，但当事人另有约定的除外；本条款的约定不完整，可能被解释为由乙方承担全部维修费用。",
        "advice": "补充约定：自然老化、设备正常损耗及非乙方原因导致的故障由甲方维修或更换，乙方仅承担使用不当或人为损坏的维修费用。",
        "law_refs": [
          "民法典第712条",
          "民法典第713条"
        ]
      },
      {
        "category_id": "sublet",
        "category_name": "转租与合租",
        "kind": "missing",
        "severity": "medium",
        "severity_label": "中",
        "title": "缺少「转租与合租」相关约定",
        "quote": "",
        "clause_index": null,
        "reason": "合同里没有找到这一类条款。没有约定不等于没有风险，出事时双方只能各说各话。",
        "advice": "写明是否允许转租/合租、室友变更流程、共同承租人的连带责任。",
        "law_refs": [
          "民法典第716条",
          "民法典第718条"
        ]
      },
      {
        "category_id": "safety",
        "category_name": "安全与合规",
        "kind": "note",
        "severity": "low",
        "severity_label": "低",
        "title": "未约定消防/空气质量责任",
        "quote": "",
        "clause_index": null,
        "reason": "群租房、新装修房的消防与甲醛风险，出事时很难追责。",
        "advice": "要求房东提供消防验收/燃气安检凭证；新装修房建议先做甲醛检测再入住。",
        "law_refs": [
          "民法典第731条"
        ]
      },
      {
        "category_id": "safety",
        "category_name": "安全与合规",
        "kind": "note",
        "severity": "low",
        "severity_label": "低",
        "title": "未约定租赁备案",
        "quote": "",
        "clause_index": null,
        "reason": "租赁备案不影响合同效力，但办居住证、子女入学、提取公积金时常常要用。",
        "advice": "签约后 30 日内和房东一起做租赁备案；合同里写明房东配合义务。",
        "law_refs": [
          "民法典第706条"
        ]
      },
      {
        "category_id": "repair",
        "category_name": "维修责任",
        "kind": "note",
        "severity": "low",
        "severity_label": "低",
        "title": "未约定维修响应时限",
        "quote": "",
        "clause_index": null,
        "reason": "只写甲方保证使用安全，没有约定报修后多久响应/维修；漏水、断电等急修时容易拖。",
        "advice": "补充：甲方应在接到报修后 24 小时内响应、72 小时内修复；逾期乙方可自行维修并从租金中扣除。",
        "law_refs": [
          "民法典第713条"
        ]
      },
      {
        "category_id": "parties",
        "category_name": "出租主体与房屋权属",
        "kind": "note",
        "severity": "low",
        "severity_label": "低",
        "title": "未附产权证/授权文件，签约前需核验",
        "quote": "",
        "clause_index": null,
        "reason": "合同只写甲方“合法拥有”房屋，但没有附产权证、授权委托书或转租同意；签约前不核验，遇到二房东/代理人就容易出事。",
        "advice": "签约前查看：①不动产权证；②产权人身份证；③如为代理人/二房东，授权委托书 + 转租同意书。",
        "law_refs": [
          "民法典第703条",
          "民法典第716条"
        ]
      }
    ]
  },
  "findings": [
    {
      "category_id": "handover",
      "category_name": "交付与验收",
      "kind": "note",
      "severity": "high",
      "severity_label": "高",
      "title": "缺少交接清单/房屋现状记录",
      "quote": "",
      "clause_index": null,
      "reason": "合同里只有“验收”字样，但没有交接清单、家电清单或水电读数；退租时押金扣减很容易变成各说各话。",
      "advice": "签约当天做交接清单 + 全屋照片/视频 + 水电燃气读数，双方签字；退租按同一份清单验收。",
      "law_refs": [
        "民法典第708条",
        "民法典第733条"
      ],
      "source": "rule",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 1.0,
      "support": "",
      "note": ""
    },
    {
      "category_id": "sublet",
      "category_name": "转租与合租",
      "kind": "missing",
      "severity": "medium",
      "severity_label": "中",
      "title": "缺少「转租与合租」相关约定",
      "quote": "",
      "clause_index": null,
      "reason": "合同里没有找到这一类条款。没有约定不等于没有风险，出事时双方只能各说各话。",
      "advice": "写明是否允许转租/合租、室友变更流程、共同承租人的连带责任。",
      "law_refs": [
        "民法典第716条",
        "民法典第718条"
      ],
      "source": "rule",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 1.0,
      "support": "",
      "note": ""
    },
    {
      "category_id": "repair",
      "category_name": "维修责任",
      "kind": "llm",
      "severity": "medium",
      "severity_label": "中",
      "title": "维修责任仅覆盖人为损坏，自然老化未约定由甲方承担",
      "quote": "如乙方因使用不当造成房屋及设施损坏的，尤其是冰箱、洗衣机、热水器、空调等重要家电，乙方自费负责维修。",
      "clause_index": 3,
      "reason": "条款只约定乙方因使用不当造成损坏时自费维修，未约定自然老化、设备正常损耗及非乙方原因故障的维修责任。依据民法典第712条，出租人应当履行租赁物的维修义务，但当事人另有约定的除外；本条款的约定不完整，可能被解释为由乙方承担全部维修费用。",
      "advice": "补充约定：自然老化、设备正常损耗及非乙方原因导致的故障由甲方维修或更换，乙方仅承担使用不当或人为损坏的维修费用。",
      "law_refs": [
        "民法典第712条",
        "民法典第713条"
      ],
      "source": "llm",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 0.9,
      "support": "出租人应当履行租赁物的维修义务，但是当事人另有约定的除外。",
      "note": ""
    },
    {
      "category_id": "deposit",
      "category_name": "押金",
      "kind": "llm",
      "severity": "medium",
      "severity_label": "中",
      "title": "押金退还缺少明确时限",
      "quote": "房屋终止租赁，甲方验收无误后，将押金退还乙方，不计利息。",
      "clause_index": 2,
      "reason": "条款仅约定验收无误后退还押金，未约定具体退还期限，乙方难以据此主张逾期责任，押金被拖延返还的风险较高。",
      "advice": "改为：交接验收无误后 3–7 个工作日内退还押金；逾期按日支付违约金。",
      "law_refs": [],
      "source": "llm",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 0.85,
      "support": "房屋终止租赁，甲方验收无误后，将押金退还乙方，不计利息。",
      "note": ""
    },
    {
      "category_id": "penalty",
      "category_name": "违约金与解除",
      "kind": "llm",
      "severity": "medium",
      "severity_label": "中",
      "title": "提前终止未约定违约金或赔偿标准",
      "quote": "租赁期间任何一方基于正当合理理由提出终止合同，须提前1个月告知对方，甲方不得拒绝退还乙方押金。",
      "clause_index": 2,
      "reason": "条款只要求提前1个月告知并退还押金，未约定提前终止的违约金或损失赔偿标准，也未界定“正当合理理由”，双方对提前解约的代价缺乏可预期性。",
      "advice": "改为：提前终止须提前30日书面通知；无正当理由的支付1个月租金作为违约金；或至少约定房东收回自住时补偿搬家费。",
      "law_refs": [],
      "source": "llm",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 0.8,
      "support": "租赁期间任何一方基于正当合理理由提出终止合同，须提前1个月告知对方，甲方不得拒绝退还乙方押金。",
      "note": ""
    },
    {
      "category_id": "safety",
      "category_name": "安全与合规",
      "kind": "note",
      "severity": "low",
      "severity_label": "低",
      "title": "未约定消防/空气质量责任",
      "quote": "",
      "clause_index": null,
      "reason": "群租房、新装修房的消防与甲醛风险，出事时很难追责。",
      "advice": "要求房东提供消防验收/燃气安检凭证；新装修房建议先做甲醛检测再入住。",
      "law_refs": [
        "民法典第731条"
      ],
      "source": "rule",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 1.0,
      "support": "",
      "note": ""
    },
    {
      "category_id": "safety",
      "category_name": "安全与合规",
      "kind": "note",
      "severity": "low",
      "severity_label": "低",
      "title": "未约定租赁备案",
      "quote": "",
      "clause_index": null,
      "reason": "租赁备案不影响合同效力，但办居住证、子女入学、提取公积金时常常要用。",
      "advice": "签约后 30 日内和房东一起做租赁备案；合同里写明房东配合义务。",
      "law_refs": [
        "民法典第706条"
      ],
      "source": "rule",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 1.0,
      "support": "",
      "note": ""
    },
    {
      "category_id": "repair",
      "category_name": "维修责任",
      "kind": "note",
      "severity": "low",
      "severity_label": "低",
      "title": "未约定维修响应时限",
      "quote": "",
      "clause_index": null,
      "reason": "只写甲方保证使用安全，没有约定报修后多久响应/维修；漏水、断电等急修时容易拖。",
      "advice": "补充：甲方应在接到报修后 24 小时内响应、72 小时内修复；逾期乙方可自行维修并从租金中扣除。",
      "law_refs": [
        "民法典第713条"
      ],
      "source": "rule",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 1.0,
      "support": "",
      "note": ""
    },
    {
      "category_id": "parties",
      "category_name": "出租主体与房屋权属",
      "kind": "note",
      "severity": "low",
      "severity_label": "低",
      "title": "未附产权证/授权文件，签约前需核验",
      "quote": "",
      "clause_index": null,
      "reason": "合同只写甲方“合法拥有”房屋，但没有附产权证、授权委托书或转租同意；签约前不核验，遇到二房东/代理人就容易出事。",
      "advice": "签约前查看：①不动产权证；②产权人身份证；③如为代理人/二房东，授权委托书 + 转租同意书。",
      "law_refs": [
        "民法典第703条",
        "民法典第716条"
      ],
      "source": "rule",
      "quote_verified": true,
      "citation_verified": true,
      "support_verified": true,
      "confidence": 1.0,
      "support": "",
      "note": ""
    }
  ],
  "stats": {
    "clauses": 6,
    "llm_calls": 5,
    "llm_findings": 3,
    "rule_findings": 9,
    "merged_findings": 9,
    "deduped": 0,
    "quote_verified": 9,
    "citation_verified": 9,
    "support_verified": 9,
    "dropped": 0,
    "errors": []
  },
  "fields": {
    "contract_id": "c001",
    "city": "广州",
    "type": "短租 / 整租",
    "rent_monthly": 1500,
    "deposit": 1500,
    "deposit_months": 1,
    "initial_payment": 4500,
    "lease_start": "2026-04-20",
    "lease_end": "2026-07-19",
    "lease_months": 3,
    "source": "manual transcript + zoomed image check",
    "verified": true,
    "needs_review": false,
    "confirmed_at": "2026-11-26",
    "confirmed_by": "user",
    "notes": "用户已确认。OCR 曾把月租识别成 0、总计 400、结束日期缺月份；以本文件为准。"
  }
};
