# 去重实验 A/B（2026-11-27）

## 目标

c008 16→12、c010 18→15，precision 87→90%+，recall 不掉。

## 试过的两种

### 1. canonical merge（按类别合并）

- deposit/repair/utilities/sublet/handover/use/dispute/parties/format 全部合成一条；
- safety 分 liability / compliance；
- term/penalty/rent 按条款聚合。

结果（5 份）：

```text
P 90%｜R 77%｜高风险 7/10
```

**过度合并**：把“押金金额”和“押金时限”、“转租授权”和“转租限制”等不同问题合并，漏 gold。

→ 已关闭。

### 2. 相似度去重（title+reason+advice Jaccard ≥ 0.55）

结果（3 份）：

| 合同 | P | R | 高风险 |
|---|---|---|---|
| c006 | 71% | 88% | 1/4 |
| c008 | 69% | 92% | 1/1 |
| c010 | 67% | 80% | 3/3 |

**没有提升**：LLM 每次输出不同，重复项不是主要矛盾；多报是“新报了一条”。

→ 恢复原去重（title Jaccard ≥ 0.6）。

### 3. LLM 输出 issue_key + 按 key 去重

- prompt 要求模型输出 `issue_key`；
- 代码按 `(category_id, issue_key)` 合并；
- 结果（5 份）：

```text
P 81%｜R 87%｜高风险 8/10
```

仍不如 baseline（P87/R97/high10/10）；已关闭，保留代码供后续。

## 结论

启发式去重 + issue_key 都到顶了。继续调阈值只会：

- 要么合过头，漏 gold；
- 要么合不掉，precision 不涨。

## 下一步

1. **先做稳定评测**：同一配置跑 3 次，取中位数，避免被 LLM 方差骗；
2. **改 prompt 约束**：同一 issue 只报 1 条、最多 3 条 high、必须给材料性；
3. 仍然不行，再考虑 cross-encoder/LLM merge。

> 不再调 Jaccard 阈值。
