# SETUP_PLAN

- 仓库：`micro-legal-agent`
- 扫描时间：2026-11-27
- 说明：本文件由只读扫描生成；**没有执行任何安装脚本**。

## 检测结果

- Node 项目：是
- Python 项目：是
- Docker：否
- 测试目录：是
- `.env` 示例键：22 个
- CI 命令：1 条

## Node

### web
```bash
cd web
npm install
npm run build
npm run dev
```

## Python

```bash
python -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python -m unittest discover -s tests -v
```

## CI 中出现的命令

```bash
python -m unittest discover -s tests -v
```

## 环境变量

- `LLM_BASE_URL`
- `LLM_API_KEY`
- `LLM_MODEL`
- `LLM_TEMPERATURE`
- `LLM_TIMEOUT`
- `LLM_MAX_RETRIES`
- `LLM_RETRY_BACKOFF`
- `VLM_BASE_URL`
- `VLM_API_KEY`
- `VLM_MODEL`
- `OCR_ENGINE`
- `EMBEDDING_BASE_URL`
- `EMBEDDING_API_KEY`
- `EMBEDDING_MODEL`
- `RERANK_MODEL`
- `DATABASE_URL`
- `UPLOAD_DIR`
- `APP_ENV`
- `APP_BASE_URL`
- `ALLOWED_ORIGINS`
- `HF_ENDPOINT`
- `HF_HUB_DISABLE_XET`

## 需要人工确认

- 哪些 Key 必填、哪些可选？
- 是否需要数据库/缓存/对象存储？
- 测试是否需要网络/外部服务？
- 是否有平台相关脚本（Windows/Linux/macOS）？
- 依赖是否有私有包/内部 registry？

## 安全扫描

- 未发现明显的硬编码密钥（不等于绝对安全）。

## 建议执行顺序

1. 人工确认上面的“需要人工确认”；
2. 在隔离环境/容器里安装依赖；
3. 先跑测试，再跑构建；
4. 记录失败项，不要直接修改业务代码；
5. 生成 `AGENTS.md` / `.env.example` / `bootstrap` 脚本；
6. 用 PR 交付，不直接 push 主分支。

> 不要自动执行未审计的 `postinstall` / `setup.py` / `make`。
