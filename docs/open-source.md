# 开源到 GitHub：可以，但先脱敏

## 现在不能直接 push 的东西

| 路径 | 原因 |
|---|---|
| `data/samples/private/` | 真实合同，含姓名/电话/身份证/地址 |
| `.env` | DeepSeek Key |
| `uploads/` | 用户上传的合同 |
| `data/cache/` | BGE 模型缓存，体积大 |
| `web/.qmuse/` | QMuse 本地绑定/日志 |
| 任何带姓名/电话的截图 | PII |

## 可以公开

- `app/`、`web/src/`、`tests/`、`scripts/`；
- `data/laws/national|local|interpretations`（官方公开文本，标注来源）；
- `data/laws/cases`（案例摘要，标注来源）；
- `docs/`；
- 脱敏后的 demo 合同。

## 建议的许可证

- 代码：MIT；
- 脱敏数据/标注：CC BY 4.0；
- 不提交模型权重（RapidOCR/BGE），提供下载脚本；
- 保留 `LICENSE` 和来源说明。

## 比赛规则

先确认比赛是否允许“赛前公开源码”。

- 允许：直接开源，放到提交材料里；
- 不允许/不确定：**先私有，提交后再开源**。

## 开源前检查

```bash
git init
git add .
git status          # 确认没有 .env、private、uploads
```

- 用 GitHub secret scanning 或 `gitleaks` 扫一遍；
- 如果 Key 曾经提交过，**立刻去 DeepSeek 控制台轮换**；
- README 写清楚：不是法律意见、gold 单标注者、法条待复核。

## 开源后别人怎么跑

```bash
cp .env.example .env      # 填自己的 Key
python -m venv .venv
.venv/bin/pip install -e ".[web,docs,rag,semantic]"
python scripts/build_law_vectors.py
python -m app.scripts.review_contract
```

## 一句话

> **代码可以 MIT 开源；真实合同、Key、上传文件绝对不能进仓库。**
>
> 先脱敏、扫密钥、确认比赛规则，再 push。
