---
name: repo-onboarding
description: Read-only scan of an old GitHub repository, generate a setup plan, and guide an AI agent through sandboxed installation, tests, and a PR without executing untrusted install scripts.
---

# Skill: repo-onboarding

## 用在哪

- 老项目 README 缺安装步骤；
- 依赖、环境变量、测试命令不清；
- 没有 `.env.example` / Docker / CI；
- 要把旧仓库接到新环境；
- 要批量看多个仓库的“配置债”。

## 原则

1. **只读扫描，不执行安装脚本**；
2. 先出 `SETUP_PLAN.md`，人确认后再执行；
3. 执行必须在隔离环境/容器；
4. 不读取/打印/提交 `.env` 和密钥；
5. 交付 PR/diff，不直接 push main。

## 工作流

```text
打开仓库
  → python scripts/repo_onboard.py --repo . --out SETUP_PLAN.md
  → 人确认环境变量/服务/私有依赖
  → python scripts/repo_onboard.py --repo . --auto
  → 读 SETUP_RESULT.md
  → 失败定位（不改业务代码）
  → 补 .env.example / AGENTS.md / bootstrap
  → PR + 报告
```

`--auto` 会在临时副本里安装并跑测试/构建：

- 默认 `npm install --ignore-scripts`；
- Python 建 `.venv-onboard`；
- 不复制 `.env`、`private`、`synthetic`、`uploads`；
- 不 push；
- 原仓库不改。

## 扫描内容

- Node：`package.json`、lockfile、scripts；
- Python：`pyproject.toml`、`requirements.txt`、tests；
- Docker / CI；
- `.env.example` 键名（不读值）；
- 明显硬编码密钥模式（只报路径，不打印值）。

## 人工确认清单

- 哪些环境变量必填？
- 是否需要数据库/Redis/对象存储？
- 测试是否需要网络/外部服务？
- 是否有私有 registry / 内部包？
- 是否有平台相关脚本？

## 安全红线

- 不跑 `curl | bash`；
- 不自动执行 `postinstall` / `setup.py` / `make`；
- 不把 token 打印到日志；
- 不直接 push main；
- 不把别人的代码/许可证混进本项目。

## 完成定义

- `SETUP_PLAN.md` 已生成并人工确认；
- 沙箱安装/测试/构建有记录；
- 失败项有定位；
- 交付 PR + 报告，不直接改 main。
