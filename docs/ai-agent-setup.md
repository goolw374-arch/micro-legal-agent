# 让 AI 编程助手配置本项目

> 适合 Codex、Claude Code、Cursor、DeepSeek Harness 等能读文件、执行命令的 AI 助手。  
> 核心：给它 **AGENTS.md + 明确目标 + 验收命令 + 禁止事项**。

---

## 0. 你需要准备

- 本机已装：Git、Python 3.12+、Node.js 20+
- 一个 DeepSeek API Key（只填本机 `.env`，不要贴到聊天里）
- AI 工具具备：读仓库、执行 shell、修改文件

---

## 1. 第一次配置：复制这段给它

```text
你是这个仓库的维护者。先读 AGENTS.md、README.md、docs/reproduce.md。

目标：在本机把「安居签 · 微型法律质询智能体」完整跑起来，并验证前后端。

硬约束：
- 不要提交 .env、真实合同、姓名/电话/身份证、uploads/、data/samples/private/、data/synthetic/；
- 不要把 API Key 打印到终端或写进任何提交；
- 不要改默认 prompt / 模型 / 检索配置；
- 只做环境配置和验证，不改业务逻辑；
- 每一步都告诉我你执行了什么命令、结果是什么。

步骤：
1. 检查 Python / Node / Git 版本；
2. 创建 .venv，安装 .[web,docs,rag]；可选安装 .[semantic]；
3. 创建 .venv-ocr，安装 rapidocr onnxruntime；
4. 复制 .env.example 为 .env，提醒我手动填 LLM_API_KEY；
5. 可选：运行 scripts/build_law_vectors.py；
6. 跑 python -m unittest discover -s tests -v；
7. 启动后端，curl /api/health；
8. 启动前端，确认 http://127.0.0.1:5173 可打开；
9. 用 data/samples/sample_contract.txt 跑一次 CLI（--no-llm）。

验收：
- 57 tests OK；
- /api/health 返回 ok；
- 前端 200；
- 没有 .env/真实合同被 git add。

完成后输出：
- 实际执行的命令；
- 失败项与修复；
- 还缺什么（例如 Key / 端口 / 依赖）。
```

---

## 2. 修 Bug：复制这段

```text
你是这个仓库的维护者。先读 AGENTS.md 和 README.md。

问题：
- 现象：<粘贴报错 / 截图 / 复现步骤>
- 期望：<期望行为>
- 范围：只改 <文件/模块>，不要动其他部分。

要求：
1. 先复现，写出根因；
2. 只做最小修复；
3. 加/改一个测试覆盖这个 bug；
4. 跑 python -m unittest discover -s tests -v；
5. 如果改了 prompt/检索/模型，必须同时跑真实 5 份 gold 和合成 5 道，附前后指标；
6. 真实指标下降就回滚；
7. 不提交 .env/真实合同/密钥。

输出：改动文件、测试结果、风险。
```

---

## 3. 加功能：复制这段

```text
你是这个仓库的维护者。先读 AGENTS.md、README.md、docs/architecture.md。

目标：<一句话描述功能>

范围：
- 只改 <模块>；
- 不改默认模型/检索/prompt；
- 不引入新依赖，除非必要并说明理由。

验收：
- 新功能有测试；
- 57 个旧测试仍通过；
- 不引入 PII/密钥；
- 更新 README 或 docs；
- 如果影响审查结果，附 1–2 个合同的前后对比。

先给计划，再动手；不要一次性改五个文件。
```

---

## 4. 不同工具的注意点

### Codex

- 给它仓库路径 + 上面 prompt；
- 允许它执行 shell；
- 让它用 `git diff` 汇报，不要直接 push。

### Claude Code

- 先读 `AGENTS.md`；
- 让它用小步提交；
- 涉及法律内容时，要求它标来源，不许编法条。

### DeepSeek Harness

- 可以在 prompt 里要求它：
  - 用只读命令先看结构；
  - 改动前先说明计划；
  - 用后台任务跑长命令；
  - 最后给 diff + 测试结果。

### Cursor / 其他

- 把 `AGENTS.md` 放在仓库根目录，多数工具会自动读；
- 如果工具不读，手动把 `AGENTS.md` 内容粘进第一条消息。

---

## 5. 不要这样用 AI

- ❌ 把 `.env`、真实合同、身份证照片贴进聊天；
- ❌ 让它“直接上线/直接 push”；
- ❌ 让它为了合成题分数改真实指标；
- ❌ 让它编法条、编案例；
- ❌ 让它一次改十个模块。

---

## 6. 最小验收清单

```text
[ ] 57 tests OK
[ ] /api/health 200
[ ] 前端 5173 可打开
[ ] /api/ocr 能识别一张图
[ ] /api/review 能出报告
[ ] 没有 .env / private / synthetic 被提交
```

---

## 一句话

> **给 AI 的不是“帮我配一下”，而是：先读 AGENTS.md，按步骤做，跑验收命令，守住禁止事项，最后给 diff 和测试结果。**
