# 地方租赁条例

## 已采集

| 城市 | 法规 | 条数 | 版本 | 生效 | 来源 |
|---|---|---|---|---|---|
| 北京 | 北京市住房租赁条例 | 75 | 2022-05-25 | 2022-09-01 | [北京人大](https://www.bjrd.gov.cn/zyfb/zt/bjsswjrdcwhd39chy/hywj/202205/t20220527_2722809.html) |
| 上海 | 上海市住房租赁条例 | 66 | 2022-11-23 | 2023-02-01 | [上海政府](https://www.shanghai.gov.cn/bzxzlzfjbzc/20230418/8a0798aa5f444182a33065910f5b272c.html) |

文件：

```text
data/laws/local/beijing_rental_regulation.jsonl
data/laws/local/shanghai_rental_regulation.jsonl
```

## 规则

- 只从地方政府/住建局/人大官网采集；
- 必须有 `city`、`effective_from`、`source_url`；
- 地方规定与民法典冲突时，以上位法为准，但地方特别规定要单独标注；
- 检索必须先按城市过滤（`review_contract` 已按 `fields.city` 过滤：全国 + 合同城市）。

## 待采集

- 深圳、广州、杭州、成都；
- 最高人民法院城镇房屋租赁合同司法解释（2020 修正）——需要官方全文源；
- 各地住房租赁合同示范文本。

## 复核

- 两个文件均 `needs_review=true`；
- 条文是脚本从官网页面抽取的，**未逐条和官方 PDF/公报核对**；
- 上线前至少抽查押金、维修、转租、备案、争议解决相关条文。
