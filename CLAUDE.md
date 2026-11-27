# CLAUDE.md

Claude Code 先读 [AGENTS.md](AGENTS.md)。要点：

- 项目：安居签 · 微型法律质询智能体（FastAPI + React + RapidOCR + BM25/BGE + DeepSeek）。
- 命令：`python -m unittest discover -s tests -v`；当前 57 个测试。
- 不提交 `.env`、真实合同、`data/samples/private/`、`data/synthetic/`、`uploads/`。
- 改 prompt/检索/模型必须同时跑真实 5 份 gold + 合成 5 道；真实指标下降就回滚。
- 不编法条、不编案例；法条必须带来源和 `needs_review`。
- 详细配置与 AI 提示词见 [docs/ai-agent-setup.md](docs/ai-agent-setup.md)。
