# 手动配置：从零跑起来

> 适合想自己控制环境、自己填 Key 的人。  
> 更细的排错见 [reproduce.md](reproduce.md)。

## 0. 准备

- Python 3.12+
- Node.js 20+
- DeepSeek API Key（可选；没有 Key 只能跑规则层）
- Windows 把命令里的 `bin/` 换成 `Scripts\`

## 1. 克隆

```bash
git clone https://github.com/你的用户名/micro-legal-agent.git
cd micro-legal-agent
```

## 2. 后端环境

```bash
python -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[web,docs,rag]"

# 可选：BGE 语义向量
.venv/bin/pip install -e ".[semantic]"
```

## 3. OCR 环境

RapidOCR 单独建 venv，避免和主环境冲突：

```bash
python -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

后端默认找：

```text
Windows: .venv-ocr/Scripts/python.exe
Linux:   .venv-ocr/bin/python
```

放别处就设置：

```ini
OCR_PYTHON=/path/to/python
```

## 4. 配置 `.env`

```bash
cp .env.example .env
```

编辑：

```ini
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-你的key
LLM_MODEL=deepseek-chat
ALLOWED_ORIGINS=*
```

> `.env` 不要提交，不要发给别人。

## 5. 生成法条向量（可选）

```bash
HF_ENDPOINT=https://hf-mirror.com HF_HUB_DISABLE_XET=1 \
  .venv/bin/python scripts/build_law_vectors.py
```

没有向量时检索自动退回 BM25 / TF-IDF。

## 6. 启动

后端：

```bash
.venv/bin/python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

前端：

```bash
cd web
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

打开：

- 前端：http://127.0.0.1:5173
- API 文档：http://127.0.0.1:8000/docs

## 7. 验证

```bash
curl http://127.0.0.1:8000/api/health
```

期望：

```json
{"ok": true, "service": "安居签 API"}
```

跑测试：

```bash
.venv/bin/python -m unittest discover -s tests -v
```

期望：

```text
Ran 57 tests
OK
```

CLI 跑一份合成合同：

```bash
.venv/bin/python -m app.scripts.review_contract \
  --contract data/samples/sample_contract.txt \
  --no-llm
```

## 8. 常见问题

| 现象 | 处理 |
|---|---|
| `ModuleNotFoundError: fastapi` | 没在 `.venv` 里装 `.[web]` |
| `/api/ocr` 503 | `.venv-ocr` 没建或没装 rapidocr |
| BGE 下载失败 | 设置 `HF_ENDPOINT=https://hf-mirror.com` |
| 手机打不开 | 前端用 `--host 0.0.0.0`，同一 Wi-Fi，放行防火墙 |
| 2G 内存 OCR 卡 | 加 2G swap，或换 4G |
