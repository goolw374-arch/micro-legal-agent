# LLM rerank / 分组检索 / 向量重排 A/B

日期：2026-11-27

## 结论

三个实验都已实现，但 **A/B 没有提升，默认关闭**：

```text
--rerank   开启 LLM 法条重排
--group    开启按风险类别分组检索
--vector   开启 BGE/TF-IDF 向量重排
```

API 默认：

```text
llm_rerank=False
grouped_retrieval=False
use_vector=False
top_k=4
retrieval_candidates=4
```

## 结果

| 配置 | 5 份 P | 5 份 R | 高风险 | 备注 |
|---|---|---|---|---|
| BM25 baseline | 87% | 97% | 10/10 | 当前默认 |
| rerank + group（top6） | 68% | 90% | 7/10 | 多报严重 |
| rerank only（c006） | 77% | 100% | 3/4 | 多报、掉高 |
| rerank union（c006） | 67% | 82% | 4/4 | 高召回但 FP 多 |

> 5 份结果来自旧版 BM25 baseline；c006 单项是后续 A/B。
> LLM 输出有方差，同一配置多次运行也会漂移。

## 为什么会掉点

1. 候选法条从 4/7 条增加到 8–12 条，模型“看到更多就多报”；
2. LLM rerank 会把规则层点名的法条排掉，导致高风险漏报；
3. 分组检索的类别 query 引入跨类噪声（如 parties/format）；
4. BGE 重排改变了 BM25 顺序，部分合同反而变差。

## 下一步

- 先做 **retrieval recall@4**，确认是“检索漏”还是“生成多报”；
- 如果检索没问题，优先做 **finding 去重/上限**，而不是加候选；
- 只有 recall@4 明显低于 80%，再调 rerank/group/vector；
- 调参时固定 temperature=0，同一配置跑 3 次取中位数，避免被方差骗。
