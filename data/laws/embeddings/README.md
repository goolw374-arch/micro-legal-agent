# 法条向量

- 模型：`BAAI/bge-small-zh-v1.5`（fastembed，512 维）
- 条数：1560
- 文件：
  - `bge_small_zh.npy`：1560×512，float32，已 L2 归一化
  - `keys.json`：`law_id:article_no` → 行号
- 生成：

```powershell
$env:HF_ENDPOINT="https://hf-mirror.com"
$env:HF_HUB_DISABLE_XET="1"
.\.venv-ocr\Scripts\python.exe scripts/build_law_vectors.py
```

- 运行时：`SemanticLawIndex` 只对 BM25 候选做重排；没装 fastembed 时退回 TF-IDF/BM25。
- 法条增删后必须重新生成；`keys.json` 的条数要和 `npy` 行数一致。
