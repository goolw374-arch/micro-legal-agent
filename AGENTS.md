# AGENTS.md

> 给 Codex / Claude Code / Cursor / DeepSeek Harness 等 AI 编程助手的项目说明。
> 先读这个文件，再读 README 和 docs。

## 项目是什么

安居签 · 微型法律质询智能体：租房合同审查 + 法条检索 + 风险报告 + 谈判话术。

- 后端：FastAPI + Python 3.12
- 前端：React 18 + Vite
- OCR：RapidOCR（本地）
- 检索：BM25 + 可选 BGE
- 模型：DeepSeek（OpenAI 兼容）
- 数据：1560 条法条、4 个案例、5 份 gold

## 目录

```text
app/          FastAPI + 领域逻辑
web/          React + Vite
data/laws/    法规/解释/案例
data/samples/ 合成示例；private 不入库
scripts/      建库/评测/OCR
tests/        单元测试
docs/         架构、评测、合成闭环、提示词调优
```

## 环境与命令

```bash
python -m venv .venv
.venv/bin/pip install -e ".[web,docs,rag]"
cp .env.example .env
# 填 LLM_API_KEY
python -m unittest discover -s tests -v
.venv/bin/python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

OCR 单独 venv：

```bash
python -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

前端：

```bash
cd web && npm install && npm run dev
```

Windows 把 `bin/` 换成 `Scripts\`。

## 绝对不能做

- 提交 `.env`、真实合同、姓名/电话/身份证、`uploads/`；
- 把 `data/samples/private/` 或 `data/synthetic/` 加入 Git；
- 在公开 Issue 贴真实合同/密钥；
- 未跑测试就提交；
- 未做 A/B 就改默认 prompt / 模型 / 检索配置；
- 为了合成题分数牺牲真实 5 份 gold 的指标。

## 改动规则

- 新增规则/提示词/检索逻辑，必须配测试；
- 改 prompt / 检索 / 模型，必须同时看：
  - 真实 5 份 gold：P/R/high；
  - 合成 5 道：P/R/high；
- 真实指标下降就回滚；
- 法条/案例必须带 `source_url`、版本、生效日、`needs_review`；
- 不把“模型感觉”当法律依据。

## 完成定义

- `python -m unittest discover -s tests -v` 通过（当前 57 个）；
- 改动有测试/文档；
- 不引入 PII/密钥；
- 涉及评测的改动，附前后指标。

## 读什么

1. `README.md`
2. `docs/architecture.md`
3. `docs/reproduce.md`
4. `docs/prompt-tuning.md`
5. `docs/self-training.md`
6. `skills/repo-onboarding/SKILL.md`（旧仓库配置）
