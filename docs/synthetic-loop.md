# 合成数据闭环：出题 → 封存答案 → 解题 → 裁判

> 这不是“训练权重”，是**自动造题 + 自动评测**。  
> 产出可用于调规则/prompt，后续数据够了再做微调。

## 为什么需要它

真实合同少、标注贵。用 LLM 出题可以快速造：

```text
有问题的合同 + 机器可判的答案
```

但必须防两件事：

1. **答案泄露**：解题器不能看到答案；
2. **自己出题自己刷分**：合成题只做训练/回归，真实合同仍留 test。

## 目录隔离（防泄漏的核心）

```text
data/synthetic/
├─ public/<case>.json       # 只含合同 + 字段（解题器唯一输入）
├─ sealed/<case>.json       # 只含答案 + SHA-256（裁判唯一输入）
├─ predictions/<case>.json  # 解题器输出
└─ scores/<case>.json       # 裁判打分
```

- `public` 里显式断言不能出现 `answer/traps/findings/must_quote/answer_sha256`；
- 解题命令只接收 `case_id`，只读 `public/`；
- 裁判只读 `sealed/` + `predictions/`；
- 答案带 SHA-256，判分前校验没被改过。

## 流程

```mermaid
flowchart LR
    G[出题器] --> P[public 合同]
    G --> S[sealed 答案]
    S --> V[裁判校验 + 哈希]
    P --> M[解题器]
    M --> R[prediction]
    V --> J[裁判打分]
    R --> J
    J --> E[错误分析]
```

## 用法

```bash
# 生成 3 道题
python -m app.scripts.synthetic_loop generate --count 3

# 逐题：解题
python -m app.scripts.synthetic_loop solve --case syn_20261127_211140_000

# 打分
python -m app.scripts.synthetic_loop judge --case syn_20261127_211140_000

# 一键跑：出题 → 解题 → 打分
python -m app.scripts.synthetic_loop run --count 3
```

## 出题器输出

```json
{
  "contract_text": "房屋租赁合同\n第1条 ...",
  "fields": {"city": "上海", "rent_monthly": 5000, "deposit": 5000},
  "traps": [
    {
      "category_id": "deposit",
      "issue_key": "deposit_timeline",
      "article_no": 4,
      "severity": "medium",
      "title": "押金退还未约定时限",
      "must_quote": "经甲方验收无误后退还押金",
      "law_refs": ["民法典第733条"]
    }
  ]
}
```

裁判会先校验：

- category / issue_key 合法；
- article_no 找得到；
- must_quote 是该条连续原文；
- law_refs 在法条库里。

不通过就作废，不拿去考解题器。

## 打分

```text
TP / FP / FN
precision / recall
高风险召回
条款定位命中
严重度一致
```

示例（1 道题）：

```text
judged syn_... P=30% R=100% high=0/1 tp=3 fp=7 fn=0
```

说明解题器把 3 个陷阱都找到了，但多报了 7 条，且高风险严重度判低。  
这正是下一步要改的。

## 重要边界

- 合成合同不是真实合同，不能拿来宣称“真实用户准确率”；
- 出题器可能出歧义题，裁判校验 + 人工抽查必须保留；
- 解题器和出题器最好不同上下文；同模型也可以，但要隔离 prompt；
- 不要在合成集上调到 100% 就上线，真实合同 test 才是最终标准。
