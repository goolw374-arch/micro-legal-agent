# 法规语料库

> 一条记录 = 一部法规的一个版本的一条条文。旧版本不删除，只写失效日。

## 当前状态（2026-11-27）

| 类别 | 状态 |
|---|---|
| 国家法律：民法典全文 | ✅ 1260 条（第 1–1260 条） |
| 行政法规：住房租赁条例（国务院令 812 号） | ✅ 50 条，2025-09-15 施行 |
| 地方租赁条例 | ✅ 北京 75 条、上海 66 条、广州 24 条（按城市分文件） |
| 司法解释 | ✅ 合同编通则解释 69 条（2023-12-05 施行）+ 城镇房屋租赁解释 16 条（2020 修正） |
| 实际案例 | 🟡 4 条（指导案例 170 号、甲醛房、擅自带看房、检测/押金退还） |
| 向量检索 | ✅ BGE-small-zh-v1.5（512 维，1560 条快照）+ TF-IDF fallback |

文件：

```text
data/laws/national/civil_code.jsonl                       # 民法典全文 1260 条
data/laws/national/housing_rental_regulation_2025.jsonl  # 国务院条例 50 条
data/laws/interpretations/contract_general_2023.jsonl    # 合同编通则解释 69 条
data/laws/interpretations/lease_2020.jsonl               # 城镇房屋租赁解释 16 条
data/laws/local/beijing_rental_regulation.jsonl          # 北京 75 条
data/laws/local/shanghai_rental_regulation.jsonl         # 上海 66 条
data/laws/local/guangzhou_housing_rental_regulation.jsonl # 广州 24 条
data/laws/cases/guiding_170.json                         # 指导案例 170 号
data/laws/cases/formaldehyde_2023.json
data/laws/cases/inspection_2025.json
data/laws/cases/deposit_detection_2024.json
data/laws/embeddings/bge_small_zh.npy                 # BGE 向量 1560×512
data/laws/embeddings/keys.json                        # law_id:article_no -> row
```

- 民法典全文来源：最高人民法院国际商事法庭（CICC）全文页；
- 国务院条例来源：中国政府网；
- 地方条例来源：北京人大、上海市政府官网；
- 所有记录 `needs_review=true`：正式上线前必须逐条比对官方 PDF/公报，并由律师/法学生复核；
- 这不是“最终法律文本”，是**待复核的种子**。

## 字段

| 字段 | 示例 | 作用 |
|---|---|---|
| `law_id` | `civil_code` | 法规标识 |
| `law_title` | 中华人民共和国民法典 | 法规名 |
| `article_no` | `712` | 条文序号（整数，便于检索） |
| `article_label` | 第七百一十二条 | 条文原序号 |
| `chapter` | 第十四章 租赁合同 | 章节 |
| `text` | 出租人应当履行…… | 条文原文 |
| `text_hash` | sha256 | 原文校验 |
| `version` | 2020-05-28 | 版本（通过/公布日） |
| `effective_from` | 2021-01-01 | 生效日 |
| `effective_to` | `null` | 失效日（null=现行） |
| `city` | 全国 | 适用范围 |
| `source_url` | https://… | 官方/官方授权来源 |
| `source_type` | official_media_xinhua | 来源类型 |
| `retrieved_at` | 2026-11-25 | 抓取日 |
| `status` | active | active / superseded / draft |
| `needs_review` | true | 是否待复核 |

## 规则

1. 法条文本必须来自官方或官方授权发布；**不接受自媒体、百科、二手解读**。
2. 每条必须有 `source_url`、`retrieved_at`、`text_hash`。
3. 旧版本不删除，只写 `effective_to`；旧合同仍可追溯。
4. 地方条例必须有 `city` 字段，检索时按城市过滤。
5. `needs_review=true` 的条文不能直接对外作为最终依据。
6. 司法解释、案例单独目录，不混进法条 JSONL。

## 怎么查询

```python
from datetime import date
from app.rag import load_law_articles, find_article, filter_effective

articles = load_law_articles("data/laws/national/civil_code.jsonl")
article = find_article(articles, "civil_code", 712, date(2026, 12, 10))
print(article.citation, article.text)
```

## 待办

- [ ] 与 flk.npc.gov.cn 逐条比对民法典全文与地方条例
- [ ] 深圳 / 广州 / 杭州 / 成都地方条例
- [ ] 《商品房屋租赁管理办法》（住建部）
- [ ] 城镇房屋租赁合同司法解释（2020修正）
- [ ] 民法典合同编通则司法解释
- [ ] 3–5 个公开案例（有案号、有来源）
- [ ] 向量检索 + 重排（当前只有 BM25）

## 复核流程

1. 从官方源抓取/复制条文；
2. 记录 `source_url`、`version`、`effective_from/to`、`retrieved_at`；
3. 与官方数据库逐条比对，确认文字、标点、条号；
4. 律师/法学生签字（记录复核人、日期）；
5. 把 `needs_review` 改成 `false`，`status` 改成 `active`；
6. 进入索引，跑回归评测。
