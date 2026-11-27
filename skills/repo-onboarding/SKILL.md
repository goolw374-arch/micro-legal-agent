# Skill: repo-onboarding

> 给 Codex / Claude Code / Cursor / DeepSeek Harness 的“旧仓库配置”技能。  
> 目标：把一个历史遗留 GitHub 项目，从“只有代码”推进到“可复现安装 + 可跑测试 + 有 setup 文档”。

## 什么时候用

- 老项目 README 缺步骤、依赖不清；
- 只有代码，没有 `.env.example` / CI / Docker；
- 要把它接到新环境（本机、服务器、CI）；
- 要批量看多个仓库的“配置债”。

## 核心原则

1. **先只读扫描**，不执行任何安装脚本；
2. 先出 `SETUP_PLAN.md`，人确认后再执行；
3. 执行必须在隔离环境/容器里；
4. 不读取、不打印、不提交 `.env` 和密钥；
5. 交付 PR/diff，不直接 push 主分支。

## 工作流

```text
clone / 打开仓库
  → 只读扫描（repo_onboard.py）
  → 生成 SETUP_PLAN.md
  → 人工确认环境变量/服务/私有依赖
  → 沙箱安装依赖
  → 跑测试 / 构建
  → 失败项定位（不改业务代码）
  → 生成 .env.example / AGENTS.md / bootstrap
  → PR + 报告
```

## 第一步：只读扫描

```bash
python scripts/repo_onboard.py --repo path/to/repo --out SETUP_PLAN.md
```

扫描内容：

- Node：`package.json`、lockfile、scripts；
- Python：`pyproject.toml`、`requirements.txt`、tests；
- Docker / CI；
- `.env.example` 的键名（不读值）；
- 明显的硬编码密钥模式（只报路径，不打印值）。

## 第二步：人工确认

- 哪些环境变量必填？
- 是否依赖数据库/Redis/对象存储？
- 测试是否需要网络/外部服务？
- 是否有私有 registry / 内部包？
- 是否有平台相关脚本？

**没有确认前，不执行安装。**

## 第三步：隔离执行

- 优先 Docker / venv / 临时目录；
- 不跑 `curl | bash`；
- 不自动执行 `postinstall` / `setup.py` / `make`，除非人确认；
- 记录每条命令的退出码。

## 第四步：验证

```text
安装依赖
→ 跑测试
→ 跑构建
→ 启动服务（如果安全）
→ 检查 README 命令是否真实可跑
```

## 第五步：交付

- `SETUP_PLAN.md`；
- `.env.example`（只放键名和示例，不放真值）；
- `AGENTS.md`（给后续 AI 的约束）；
- `bootstrap.sh` / `bootstrap.ps1`（可选，需人工审核）；
- PR 说明：检测结果、执行命令、失败项、风险。

## 能自动化多少

| 环节 | 自动化 |
|---|---|
| 识别语言/包管理器/测试命令 | ✅ 高 |
| 生成 setup 计划 | ✅ 高 |
| 发现缺失 `.env` / CI / Docker | ✅ 高 |
| 沙箱安装 + 跑测试 | ✅ 中（需要权限） |
| 补 `.env.example` / AGENTS.md | ✅ 中 |
| 私有依赖/数据库/密钥 | ❌ 需要人 |
| 修业务代码 | ❌ 不应自动 |

## 安全红线

- 不执行未审计脚本；
- 不读取/上传 `.env`；
- 不把 token 打印到日志；
- 不直接 push main；
- 不把别人的代码/许可证混进本项目。

## 一句话

> **先扫描、再确认、后沙箱执行、最后 PR；能自动化的是“发现和计划”，不是“盲目跑别人的安装脚本”。**
