# 安居签 · 租房合同体检 Agent

> 签之前，先过一遍。

安居签是一个面向租客的租房合同审查与谈判助手：上传合同照片/文本，逐条找出押金、维修、转租、违约金、安全责任等风险，给出**原文 + 法条 + 修改建议 + 谈判话术**。

> 风险提示，不构成法律意见。重大纠纷请咨询执业律师或当地法律援助。

---

## 功能

- **合同上传**：jpg / png / pdf / txt / md；图片走本地 RapidOCR，PDF 优先读文本层。
- **OCR 可编辑**：识别结果直接进入“合同原文”，错字可以手动改。
- **字段确认**：月租、押金、租期、城市由用户确认，避免 OCR 误读进入报告。
- **14 类风险审查**：主体/押金/租金/租期/违约金/维修/费用/转租/交接/使用/安全/争议/隐私/格式条款。
- **规则 + LLM 双层判断**：规则负责缺失、金额、期限等可复现判断；LLM 负责语义判断。
- **原文/法条核对**：LLM 给出的 quote、support、law_refs 会被本地校验，减少编造。
- **风险报告**：高/中/低 + 评分 + 原文 + 理由 + 建议。
- **谈判话术**：`POST /api/negotiate` 生成 friendly / firm / fallback 三条消息，失败回退模板。
- **法规检索**：BM25 + 可选 BGE 语义重排；按城市过滤“全国 + 合同城市”。

---

## 架构

```mermaid
flowchart LR
    U[租客] --> W[React + Vite]
    W -->|/api/ocr| O[RapidOCR]
    W -->|/api/review| A[FastAPI]
    W -->|/api/negotiate| N[谈判话术]
    A --> R[规则引擎]
    A --> B[BM25 / BGE 检索]
    A --> L[DeepSeek]
    A --> V[原文 / 法条 / 引用校验]
```

设计原则：**薄 Agent，厚能力**。不做多 Agent 编排，把可复现的判断交给代码，把语义判断交给模型，再用本地校验兜底。

更多：

- [架构](docs/architecture.md)
- [架构决策](docs/architecture-decisions.md)
- [LLM / 代码边界](docs/llm-code-boundary.md)
- [检索与栈](docs/rag-and-stack.md)

---

## 快速开始

### 1. 环境

- Python 3.12+
- Node.js 20+
- 可选：DeepSeek API Key（没有 Key 时规则层仍可跑）

### 2. 后端

> Windows 下把下文命令里的 `bin/` 换成 `Scripts\`，例如 `.venv\Scripts\pip`。

```bash
python -m venv .venv
.venv/bin/pip install -e ".[web,docs,rag]"

# 可选：BGE 语义向量
.venv/bin/pip install -e ".[semantic]"

cp .env.example .env
# 编辑 .env，填入 LLM_API_KEY
```

OCR 单独一个 venv（Windows 用 `.venv-ocr\Scripts\python.exe`，Linux 用 `.venv-ocr/bin/python`）：

```bash
python -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

启动：

```bash
.venv/bin/python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

### 3. 语义向量（可选）

```bash
HF_ENDPOINT=https://hf-mirror.com HF_HUB_DISABLE_XET=1 \
  .venv/bin/python scripts/build_law_vectors.py
```

没有生成向量时，检索自动退回 BM25 / TF-IDF。

### 4. 前端

```bash
cd web
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

打开：

- 前端：http://127.0.0.1:5173
- API 文档：http://127.0.0.1:8000/docs

---

## API

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| POST | `/api/ocr` | 图片/PDF/txt 转文字 |
| POST | `/api/review` | 合同文本 + 字段 → 风险报告 |
| POST | `/api/negotiate` | findings → 三条谈判话术 |

示例：

```bash
curl -X POST http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"text":"合同正文...","fields":{"city":"广州","rent_monthly":1500,"deposit":1500}}'
```

---

## 数据与评测

### 合同

仓库**不包含真实合同**。真实样本在本地 `data/samples/private/`，已被 `.gitignore` 排除。

公开示例：

- `data/samples/sample_contract.txt`：合成合同，故意埋了 6 个风险点；
- `data/samples/sample_chat.json`：合成聊天承诺。

### 法规库

| 类别 | 条数 |
|---|---|
| 民法典全文 | 1260 |
| 国务院《住房租赁条例》（2025-09-15 施行） | 50 |
| 合同编通则司法解释（2023-12-05 施行） | 69 |
| 城镇房屋租赁司法解释（2020 修正） | 16 |
| 北京住房租赁条例 | 75 |
| 广州房屋租赁管理规定 | 24 |
| 上海住房租赁条例 | 66 |
| **合计** | **1560** |

全部 `needs_review=true`：未逐条对照官方 PDF/公报，不能直接当最终法律依据。

### 指标

5 份合同、60 条 gold（单标注者、AI 辅助）：

```text
precision 87%
recall 97%
高风险 10/10
```

> 这是小样本、单标注者、AI 辅助结果，不是 benchmark，也不代表泛化准确率。
> 评测协议与实验记录见 [docs/eval-protocol.md](docs/eval-protocol.md)、[data/eval/SUMMARY.md](data/eval/SUMMARY.md)。

---

## 目录

```text
anjuqian/
├─ app/
│  ├─ api/          # FastAPI
│  ├─ domain/       # 分类、规则、报告
│  ├─ parsing/      # 条款切分
│  ├─ review/       # 检索、LLM、校验、去重
│  ├─ rag/          # 法条加载、BM25、向量
│  ├─ llm/          # OpenAI 兼容客户端
│  ├─ privacy/      # PII 脱敏
│  └─ scripts/      # CLI
├─ data/
│  ├─ laws/         # 法条 / 司法解释 / 案例 / 向量
│  ├─ samples/      # 合成示例；private 不入库
│  └─ eval/         # gold 与评测记录
├─ docs/
├─ deploy/          # systemd / nginx
├─ scripts/         # 建库、评测、导入
├─ tests/
├─ web/             # React + Vite
├─ pyproject.toml
└─ .env.example
```

---

## 测试

```bash
.venv/bin/python -m unittest discover -s tests -v
```

当前 **55 个测试**通过。

---

## 边界与限制

- 不是法律意见；高风险条款建议找律师/法律援助。
- OCR 对手写数字不稳定，所以有“合同原文可编辑 + 字段确认”。
- 目前只有 5 份完整住宅合同；gold 是单标注者、AI 辅助，不是双人独立标注。
- 法条库、案例库仍在补齐；所有法条 `needs_review=true`。
- 不做找房、签约、支付、担保、律师撮合。

---

## 部署

见 [deploy/README.md](deploy/README.md)：FastAPI + systemd + nginx + HTTPS；前端可托管在 QMuse。

> QMuse 云服务是 Hono/JS 云函数，跑不了本项目的 Python OCR/BGE；本项目走 `--cloud-mode EXTERNAL` + 外部 Python 后端。

---

## 开源与安全

- [开源检查清单](docs/open-source.md)
- 不要提交 `.env`、真实合同、上传文件；密钥泄露请立即轮换。
- 安全问题见 [SECURITY.md](SECURITY.md)。

---

## License

[MIT](LICENSE)

法条文本来自官方公开来源，标注在 `data/laws/sources.json`；案例为公开案例摘要，详见 `data/laws/cases/README.md`。
