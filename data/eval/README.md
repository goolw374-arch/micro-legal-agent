# 标注说明

## 文件

- `gold_set.template.csv`：标注模板，一行一条风险标签。
- 真实标注文件命名：`gold_dev.csv` / `gold_test.csv`，不要提交到公开仓库（含合同原文时）。

## 字段

| 字段 | 说明 |
|---|---|
| `contract_id` | 合同编号，如 `c001`，不要写真实姓名/地址 |
| `source_type` | 标准中介 / 二房东 / 合租转租 / 扫描件 |
| `city` | 城市，用于地方法规检索 |
| `clause_index` | 条款序号，对应切分后的第 N 条；全文级问题填 0 |
| `category_id` | 14 类之一，见 `app/domain/taxonomy.py` |
| `severity` | high / medium / low |
| `quote` | 原文摘录，≤ 60 字 |
| `note` | 一句话说明为什么是风险 |
| `annotator` | A / B / C（裁决人） |

## 流程

1. A、B 各自独立标注同一份合同，不互相看。
2. 分歧条目由 C 裁决，记录理由。
3. 计算两人一致率；低于 80% 的类别，先统一口径再标。
4. 冻结 dev/test 切分，test 集在 12/2 前不用于调参。

## 注意

- 只标“合同条款本身”的风险，不标“用户可能没看懂”的问题。
- 同一 clause 同一 category 只标一条，取最高严重度。
- 缺失条款：`clause_index=0`，`quote` 留空，`note` 写“合同未约定……”。

## 合成样本不进入 gold set

`data/samples/sample_contract.txt` 和 `sample_chat.json` 是为了验证管线写的合成数据，
只能做回归测试（fixture），不能作为准确率统计的样本。
