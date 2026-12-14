<!-- study-only-notice -->
> [!IMPORTANT]
> **学习用途声明 / Study-Only Notice**
>
> 本仓库仅用于个人学习与记录，内容均为个人学习笔记，不构成正式文档或教学材料。如需使用、引用或转载，请先通过邮箱 **3201344892@qq.com** 联系我取得授权；**禁止将本仓库内容用于任何比赛、竞赛或类似活动**。详见 [NOTICE.md](NOTICE.md) 与 [LICENSE](LICENSE)。
>
> This repository is for personal study and note-taking only. All content is personal study notes, not official documentation or teaching material. Please contact **3201344892@qq.com** before using, quoting, or reposting any content. **Use in any competition, contest, or similar event is strictly prohibited.** See [NOTICE.md](NOTICE.md) and [LICENSE](LICENSE).

---

# 安居签 · 微型法律质询智能体

中文 | [English](./README.en.md)

> 一个只做租房合同的“微型法律质询智能体”：  
> 你把合同给它，它逐条回答——**哪里有问题、依据是什么、风险多大、怎么改、怎么谈。**

> ⚠️ 风险提示，不构成法律意见。重大纠纷请咨询执业律师或当地法律援助。

---

## 1. 它是什么

不是通用法律聊天机器人，而是一个**窄领域、可核对、能落地**的法律质询 Agent：

```text
合同照片/文本
  → 条款切分
  → 规则初筛
  → 法条检索（BM25 + BGE）
  → LLM 逐条质询
  → 原文/法条/引用校验
  → 风险报告 + 谈判话术
```

它回答四类问题：

| 用户的问题 | Agent 的交付 |
|---|---|
| 这份合同哪里有问题？ | 风险报告：原文 + 法条 + 后果 + 修改建议 |
| 这条到底什么意思？ | 条款解释 + 法条依据 |
| 房东不肯改怎么办？ | friendly / firm / fallback 三条话术 |
| 退租押金被扣怎么办？ | 证据清单 + 谈判/投诉路径 |

**移动端 / 多页：** 相机拍摄 + 相册/文件选择；支持多选图片与桌面拖拽文件夹（按文件名顺序逐页 OCR）；safe-area 适配；输入框 16px 防 iOS 缩放。

**不做：** 找房、签约、支付、担保、律师撮合、通用法律咨询。

> 长期目标不是“通用法律问答”，而是从租房合同这个切口，长成**可核对、可执行、可审计**的大型法律智能体。
> 路线与边界见 [VISION.md](VISION.md)。

---

## 2. 一次质询发生了什么

```mermaid
sequenceDiagram
    participant U as 用户
    participant W as React / QMuse
    participant A as FastAPI
    participant O as RapidOCR
    participant R as 规则 + 检索
    participant L as DeepSeek
    participant V as 校验

    U->>W: 拍照 / 上传合同
    W->>A: POST /api/ocr
    A->>O: 图片 / PDF
    O-->>A: 文字
    A-->>W: 合同原文（可编辑）
    U->>W: 确认月租 / 押金 / 租期
    W->>A: POST /api/review
    A->>R: 切分条款 + 规则初筛 + BM25/BGE 检索
    R-->>A: 候选法条 + 规则提示
    A->>L: 当前条款 + 候选法条 + 字段
    L-->>A: findings JSON
    A->>V: 核对 quote / support / law_refs
    V-->>A: 通过 / 降级 / 丢弃
    A-->>W: 评分 + findings
    U->>W: 生成谈判话术
    W->>A: POST /api/negotiate
    A->>L: findings
    L-->>A: 三条话术
    A-->>W: friendly / firm / fallback
```

关键点：**模型只负责“判断语义”，代码负责“可复现事实”**。

| 谁做 | 做什么 | 为什么 |
|---|---|---|
| 代码 | 切分、金额/期限计算、缺失检测、法条检索、引用校验 | 必须可复现、可测试 |
| LLM | 这条到底在说什么、对租客影响多大、怎么改 | 语义判断 |
| 校验层 | quote 是否在原文、法条是否存在、support 是否可核对 | 防编造 |
| 用户 | 确认月租/押金/租期/城市 | OCR 会错，关键字段必须人工确认 |

---

## 3. 架构

```mermaid
flowchart TB
    subgraph CLIENT["表现层"]
        W["React + Vite<br/>拍照 / 编辑 / 报告 / 话术"]
    end

    subgraph API["接口层 · FastAPI"]
        H["/api/health"]
        O["/api/ocr"]
        R["/api/review"]
        N["/api/negotiate"]
    end

    subgraph CORE["能力层"]
        S["条款切分<br/>segmenter"]
        K["规则引擎<br/>14 类风险 / 11 组检查"]
        Q["检索<br/>BM25 + BGE + 城市过滤"]
        P["LLM 编排<br/>逐条质询 + JSON"]
        V["校验<br/>quote / citation / support"]
        D["去重 / 严重度校准 / 评分"]
    end

    subgraph DATA["知识与数据"]
        L[("法规库 1560 条<br/>民法典 / 条例 / 解释 / 地方法规")]
        E[("案例 4 条")]
        G[("gold 5 份 / 60 条")]
    end

    W --> H & O & R & N
    O --> OCR["RapidOCR"]
    R --> S --> K --> Q --> P --> V --> D
    Q --> L
    P --> LLM["DeepSeek API"]
    D --> W
    N --> LLM
```

设计原则：**薄 Agent，厚能力**。

- 不做多 Agent：一条主线，拆开只会增加延迟和故障点；
- 不做固定工作流：哪些条款要审、要不要改，由规则 + LLM 结合判断；
- 不做微调：5 份合同、60 条 gold 不够，先靠 prompt + 规则 + 检索；
- 不迷信向量：BM25 是默认，BGE 是可选重排，A/B 不达标就不默认开。

---

## 4. 技术栈与选型理由

| 层 | 选型 | 为什么 |
|---|---|---|
| 前端 | React 18 + Vite | 拍照/OCR/编辑/报告交互多；QMuse 也要求 React |
| 后端 | FastAPI | Python 生态能跑 OCR/BGE；接口轻 |
| OCR | RapidOCR + onnxruntime | 本地、免费、中文印刷体够用；手写会错，所以原文可编辑 |
| 条款切分 | 规则 + 中文标题层级 | 合同有“第X条/一、/1、”层级，先切对再谈审 |
| 规则 | 14 类风险、11 组检查 | 缺失条款、金额/期限/比例越界、单方条款可复现 |
| 检索 | BM25；可选 BGE-small-zh | BM25 抓关键词，BGE 抓语义；按城市过滤 |
| 模型 | DeepSeek `deepseek-chat` | 中文法律文本推理；OpenAI 兼容，换模型只改 BASE_URL |
| 校验 | 本地 quote/citation/support | 防止模型编原文、编法条 |
| 隐私 | 跳过前言、safe_fields | 姓名/电话/身份证不进 prompt、不进报告 |
| 测试 | `unittest`，57 个 | 规则/切分/校验/去重/LLM 客户端都可离线测 |

---

## 5. 知识库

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

- 检索按 `fields.city` 过滤：全国法 + 合同城市地方条例；
- 全部 `needs_review=true`：未逐条对照官方 PDF/公报，不能直接当最终法律依据；
- 案例 4 条，见 `data/laws/cases/`。

---

## 6. 如何复现

> 详细版（Windows、常见问题、API 示例）见 [docs/reproduce.md](docs/reproduce.md)。

### 6.0 环境

- Python 3.12+
- Node.js 20+
- 可选：DeepSeek API Key

> Windows 下把命令里的 `bin/` 换成 `Scripts\`。

### 6.0.1 两种配置方式

**A. 手动配置**

按下面的 6.1–6.8 一步步来；完整版见 [docs/setup-manual.md](docs/setup-manual.md)。

**B. 让 AI 编程助手配置**

把仓库交给 Codex / Claude Code / Cursor / DeepSeek Harness，先读 [AGENTS.md](AGENTS.md)，再用 [docs/ai-agent-setup.md](docs/ai-agent-setup.md) 里的提示词模板。

> 给 AI 的重点不是“帮我配一下”，而是：读 AGENTS.md、按步骤做、跑验收、守住禁止事项、最后给 diff 和测试结果。

### 6.1 后端

```bash
git clone https://github.com/你的用户名/micro-legal-agent.git
cd micro-legal-agent

python -m venv .venv
.venv/bin/pip install -e ".[web,docs,rag]"

# 可选：BGE 语义向量
.venv/bin/pip install -e ".[semantic]"

cp .env.example .env
# 编辑 .env，填入 LLM_API_KEY
```

### 6.2 OCR 环境

```bash
python -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

> 后端默认找 `.venv-ocr/Scripts/python.exe`（Windows）或 `.venv-ocr/bin/python`（Linux）；
> 也可以用 `OCR_PYTHON=/path/to/python` 覆盖。

### 6.3 生成法条向量（可选）

```bash
HF_ENDPOINT=https://hf-mirror.com HF_HUB_DISABLE_XET=1 \
  .venv/bin/python scripts/build_law_vectors.py
```

没有向量时，检索自动退回 BM25 / TF-IDF。

### 6.4 启动后端

```bash
.venv/bin/python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

### 6.5 启动前端

```bash
cd web
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

打开：

- 前端：http://127.0.0.1:5173
- API 文档：http://127.0.0.1:8000/docs

### 6.6 跑测试

```bash
.venv/bin/python -m unittest discover -s tests -v
```

期望：

```text
Ran 57 tests
OK
```

### 6.7 不用前端，直接跑 CLI

```bash
.venv/bin/python -m app.scripts.review_contract \
  --contract data/samples/sample_contract.txt \
  --no-llm
```

### 6.8 直接调 API

```bash
curl -X POST http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"text":"合同正文...","fields":{"city":"广州","rent_monthly":1500,"deposit":1500}}'
```

---

## 7. 评测

5 份住宅合同、60 条 gold（单标注者、AI 辅助）：

```text
precision 87%
recall 97%
高风险 10/10
```

> 这是小样本、单标注者、AI 辅助结果，不是 benchmark，也不代表泛化准确率。
> 评测协议见 [docs/eval-protocol.md](docs/eval-protocol.md)，实验记录见 [data/eval/](data/eval/)。

做过的实验（默认关闭）：

- LLM 法条重排；
- 按风险类别分组检索；
- BGE 语义重排；
- 三种去重方案。

结论：没有一项稳定超过 baseline，所以默认全部关闭；详见 `data/eval/RERANK_AB.md`、`RETRIEVAL.md`、`DEDUPE_AB.md`。

### 7.1 合成数据闭环（防答案泄漏）

```bash
python -m app.scripts.synthetic_loop run --count 3
```

- 出题器生成 `public/合同` 与 `sealed/答案` 两份文件；
- 解题器只读 `public/`，代码断言里面没有答案字段；
- 裁判只读 `sealed/` + `predictions/`，判分前校验答案 SHA-256；
- 这不是训练权重，是自动造题 + 自动评测。

详见 [docs/synthetic-loop.md](docs/synthetic-loop.md)。

> 这套闭环的长期形态叫“自己训练自己”：Generator–Solver–Judge，先自动找错，再逐步走向 prompt/规则优化与微调。
> 设计、风险与路线见 [docs/self-training.md](docs/self-training.md)。
> 提示词 A/B 记录见 [docs/prompt-tuning.md](docs/prompt-tuning.md)。

---

## 8. 目录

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
├─ scripts/         # 建库、评测、OCR
├─ tests/
├─ web/             # React + Vite
├─ pyproject.toml
└─ .env.example
```

---

## 9. 边界

- 不是法律意见；高风险条款建议找律师/法律援助；
- OCR 对手写数字不稳定，所以有“合同原文可编辑 + 字段确认”；
- 目前只有 5 份完整住宅合同；gold 是单标注者、AI 辅助；
- 法条库仍在补齐，全部 `needs_review=true`；
- 不做找房、签约、支付、担保、律师撮合。

---

## 10. 部署

见 [deploy/README.md](deploy/README.md)。

> QMuse 云服务是 Hono/JS 云函数，跑不了本项目的 Python OCR/BGE；本项目走 `--cloud-mode EXTERNAL` + 外部 Python 后端。

---

## 11. 开源与安全

- 维护者与协作方式：[MAINTAINERS.md](MAINTAINERS.md)
- 联系邮箱：**3201344892@qq.com**
- 欢迎一起维护：合同样本、法规/案例、评测、前端、部署、文档。
- [开源检查清单](docs/open-source.md)
- 不要提交 `.env`、真实合同、上传文件；密钥泄露请立即轮换。
- 安全问题见 [SECURITY.md](SECURITY.md)。

---

## 12. 旧仓库自动配置 Skill

给“历史遗留项目、只有代码没有安装步骤”的场景：

- Skill：[skills/repo-onboarding/SKILL.md](skills/repo-onboarding/SKILL.md)
- 独立仓库：https://github.com/goolw374-arch/one-click-repo-setup
- 扫描器：[scripts/repo_onboard.py](scripts/repo_onboard.py)

```bash
python scripts/repo_onboard.py --repo path/to/old-repo --out SETUP_PLAN.md
```

它只做**只读扫描**，不会执行安装脚本，输出：

- 语言 / 包管理器 / 测试命令；
- `.env.example` 的键名（不读值）；
- Docker / CI 命令；
- 疑似硬编码密钥路径；
- 需要人工确认的问题。

然后由 AI 助手按 `SETUP_PLAN.md` 在隔离环境里执行，最后交 PR。

示例：[docs/setup-plan-example.md](docs/setup-plan-example.md)。

---

## License

[保留所有权利](LICENSE) · 详见 [NOTICE.md](NOTICE.md)

