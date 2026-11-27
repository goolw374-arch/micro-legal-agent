# 检索评测 recall@4（2026-11-27）

## 数据

- 20 条查询，来自 5 份 gold 的高/中风险；
- 每条标 1–3 条“应该被检索到”的法条；
- 语料 1560 条（民法典 + 国务院条例 + 司法解释 + 北京/广州/上海地方条例）。
- 文件：`data/eval/retrieval_queries.json`、`scripts/eval_retrieval.py`

## 结果

| 配置 | recall@4 | 全命中查询 |
|---|---|---|
| 纯 BM25 | **37.1%**（13/35） | 25%（5/20） |
| BM25 + 分类 curated hints | **100%**（35/35） | 100%（20/20） |

## 关键发现

1. **纯 BM25 在 1560 条语料上召回很差**：
   - 押金问题检索到 2025 条例第 10 条，但漏民法典 733；
   - 违约金问题被北京/上海地方条例挤掉民法典 585；
   - 交接问题漏 708/733，租金问题漏 721/722。
2. 加“分类 → 关键法条”提示后，20 条全部命中。
3. 但 **这是 in-sample**：查询和 hints 是一起设计的，100% 不能外推；需要新的 held-out 查询。
4. 端到端 5 份合同加 hints 后：
   - P 71%、R 87%、高风险 9/10；
   - 比 baseline（P87/R97/high10/10）差；
   - 原因：法条变多 → LLM 多报，precision 掉。

## 结论

- 检索层已有可用方案（`search_with_hints` / `--hints`）；
- 但**不能默认开**：会加重 LLM 多报；
- 下一步优先做 **finding 去重/上限**，把 precision 拉回 90%+，再决定是否开 hints；
- 需要一份**独立 held-out** 的 retrieval 查询集，避免“自己出题自己答”。

## 复现

```powershell
python scripts/eval_retrieval.py --top-k 4
$env:HF_ENDPOINT="https://hf-mirror.com"
.\.venv-ocr\Scripts\python.exe -m app.scripts.review_contract ... --hints
```
