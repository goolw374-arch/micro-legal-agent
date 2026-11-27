# 复现指南

> 目标：从零把「安居签 · 微型法律质询智能体」跑起来，并能复现一次合同审查。

## 0. 你需要

| 依赖 | 版本 | 用途 |
|---|---|---|
| Python | 3.12+ | FastAPI / OCR / 检索 |
| Node.js | 20+ | React 前端 |
| DeepSeek API Key | 可选 | LLM 审查；没有 Key 只跑规则 |
| 磁盘 | 2GB+ | 模型缓存 + 法条 |

---

## 1. 后端

```bash
git clone https://github.com/你的用户名/micro-legal-agent.git
cd micro-legal-agent

python -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[web,docs,rag]"
```

Windows：

```powershell
python -m venv .venv
.venv\Scripts\pip install -e ".[web,docs,rag]"
```

### 可选：BGE 语义向量

```bash
.venv/bin/pip install -e ".[semantic]"
```

---

## 2. 配置

```bash
cp .env.example .env
```

编辑 `.env`：

```ini
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-你的key
LLM_MODEL=deepseek-chat
ALLOWED_ORIGINS=*
```

没有 Key 也能跑规则层（`--no-llm`），但 `/api/review` 的 LLM 部分会失败。

---

## 3. OCR 环境

RapidOCR 单独建 venv：

```bash
python -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

Windows：

```powershell
python -m venv .venv-ocr
.venv-ocr\Scripts\pip install rapidocr onnxruntime
```

后端会按系统自动找：

```text
Windows: .venv-ocr/Scripts/python.exe
Linux:   .venv-ocr/bin/python
```

如果放在别处，设置：

```ini
OCR_PYTHON=/path/to/python
```

---

## 4. 生成法条向量（可选）

```bash
HF_ENDPOINT=https://hf-mirror.com HF_HUB_DISABLE_XET=1 \
  .venv/bin/python scripts/build_law_vectors.py
```

输出：

```text
data/laws/embeddings/bge_small_zh.npy
data/laws/embeddings/keys.json
```

没有生成时，检索自动退回 BM25 / TF-IDF，不会崩。

---

## 5. 启动

### 后端

```bash
.venv/bin/python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Windows：

```powershell
.venv\Scripts\python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

检查：

```bash
curl http://127.0.0.1:8000/api/health
```

### 前端

```bash
cd web
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

打开 http://127.0.0.1:5173

---

## 6. 跑一次 CLI

```bash
.venv/bin/python -m app.scripts.review_contract \
  --contract data/samples/sample_contract.txt \
  --no-llm
```

期望看到：

```text
条款：13 条
评分：39 / D
高 6｜中 4｜低 1
```

（数字可能随规则调整略有变化。）

---

## 7. 跑测试

```bash
.venv/bin/python -m unittest discover -s tests -v
```

期望：

```text
Ran 55 tests
OK
```

---

## 8. 调 API

```bash
curl -X POST http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{
    "text": "房屋租赁合同...",
    "fields": {"city": "广州", "rent_monthly": 1500, "deposit": 1500}
  }'
```

OCR：

```bash
curl -X POST http://127.0.0.1:8000/api/ocr \
  -F "file=@data/samples/sample_contract.txt"
```

谈判：

```bash
curl -X POST http://127.0.0.1:8000/api/negotiate \
  -H "Content-Type: application/json" \
  -d '{"findings":[{"category_id":"deposit","severity":"medium","title":"押金退还无时限","advice":"改为 7 个工作日内退还"}]}'
```

---

## 9. 常见问题

| 现象 | 处理 |
|---|---|
| `/api/ocr` 503 | `.venv-ocr` 没建，或没装 rapidocr |
| `ModuleNotFoundError: fastapi` | 没在 `.venv` 里装 `.[web]` |
| BGE 下载失败 | 设置 `HF_ENDPOINT=https://hf-mirror.com`、`HF_HUB_DISABLE_XET=1` |
| 2G 内存 OCR 卡 | 加 2G swap，或换 4G |
| 前端 404 | 后端没起，或 `VITE_API_BASE` 指错 |
| 报告空白 | 看浏览器 Console，通常是 API 失败 |

---

## 10. 复现边界

- 真实合同不在仓库；`data/samples/sample_contract.txt` 是合成示例；
- gold 是 5 份真实合同的人工标注，仓库只保留无 PII 的标题/类别/严重度；
- 法条 `needs_review=true`，不能当最终法律依据；
- LLM 输出有方差，同一合同多次跑可能略有不同。
