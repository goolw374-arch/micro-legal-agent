# 安居签 · 智能体架构

> 薄 Agent，厚能力：Agent 核心只负责“决定下一步”，领域能力放在 Skills / Tools / 知识层。

## 0. 先分清两个东西

- **阿宝许愿池**：一个需求收集表单，不是智能体。
- **安居签**：一个垂直任务型智能体。下面说的都是它。

## 1. 它凭什么算智能体

| 条件 | 安居签的做法 |
|---|---|
| 目标 | 用户说“帮我看看这份合同”，不是填固定表单 |
| 计划 | 自己决定审哪几类、要不要追问、要不要检索 |
| 工具 | 解析、切分、法规检索、工商核验、存档、提醒 |
| 状态 | 案件状态机 + 对话 + 证据 + 提醒 |
| 恢复 | 工具失败降级、引用校验失败删除、找不到法条说“待核实” |

结论：**垂直任务型智能体**，不是通用助手，也不是“一个 prompt 套壳”。

## 2. “小型”小在哪

- **范围小**：只做租房合同，签约前到退租后。
- **核心小**：单 Agent、6 个 Skill、6 个 Tool。
- **闭环不小**：合同审查 → 谈判 → 签约 → 验房 → 押金 → 证据。
- **护城河不在框架**：在 14 类风险 taxonomy、证据链、版本化法规库。

一句话：**小在范围，不小在闭环。**

## 3. 分层架构

```mermaid
flowchart TB
    U["用户目标 + 合同 + 聊天"] --> SM["案件状态机"]
    SM --> PL["Planner<br/>下一步做什么"]
    PL --> TR["Tool Router"]
    TR --> SK["Skills<br/>审查 / 谈判 / 验房 / 押金 / 聊天抽取"]
    TR --> TL["Tools<br/>解析 / 切分 / 检索 / 核验 / 存档 / 提醒"]
    SK --> KB["知识层<br/>版本化法规库 + playbook"]
    TL --> KB
    SK --> EV["证据层<br/>承诺 / 冲突 / 事实链"]
    EV --> SM
    KB --> VE["Verifier<br/>引用 / 版本 / schema"]
    VE --> SM
    SM --> OUT["报告 / 条款 / 话术 / 证据包"]
    OUT --> U
    SM --- MEM[("记忆")]
    SM --- TRC["Trace"]
```

| 层 | 组件 | 职责 | 现在 |
|---|---|---|---|
| L1 交互 | Web / CLI | 案件、上传、对话、报告、确认 | CLI ✅ / Web 🚧 |
| L2 编排 | 状态机、Planner、Tool Router、记忆、护栏、Trace | 决定下一步、调工具、管状态、兜底 | 🚧 |
| L3 能力 | 6 个 Skill | 审查、谈判、改条款、验房、押金、聊天抽取 | 规则层 ✅ / LLM 🚧 |
| L4 工具 | doc-parse、segment、law-search、business、vault、calendar | 确定性执行 | 解析/切分 ✅ / 其余 🚧 |
| L5 知识 | 法规库、playbook、taxonomy、retriever、verifier | 事实与引用 | taxonomy ✅ / RAG 🚧 |
| L6 证据 | 证据库、承诺、冲突、事实链 | 合同之外的证据 | 冲突检测 ✅ / 抽取 🚧 |
| L7 基础 | DB、对象存储、日志、评测 | 持久化、可观测、可评测 | 部分 ✅ |

## 4. 运行环：一次咨询怎么走

| 步 | 谁 | 输入 | 输出 | 失败时 |
|---|---|---|---|---|
| 0 建案 | 代码 | 用户目标 + 文件 | case + 状态 | 文件格式不支持 → 提示换格式 |
| 1 感知 | 代码 | 合同/聊天 | 条款、金额、承诺候选 | 解析失败 → 提示；不猜 |
| 2 计划 | LLM | 画像 + 规则摘要 | 审哪几类、问什么、调什么工具 | JSON 不合法 → 重试 1 次 → 规则兜底 |
| 3 取证 | 代码 | 计划 | 法条候选、工商信息、条款 | 检索为空 → 标“待核实” |
| 4 判断 | LLM | 条款 + 证据 | findings（等级/理由/建议） | 低置信 → 降级 + 建议人工 |
| 5 校验 | 代码 | findings | 合法 findings | 引用不存在 → 删除引用 |
| 6 决策 | 状态机 | 校验结果 | 追问 / 继续 / 交付 | 缺信息 → 只问 1–3 个 |
| 7 交付 | 代码+模板 | findings + 证据 | 报告/条款/话术/证据包 | 渲染失败 → 返回 JSON |
| 8 留痕 | 代码 | 全过程 | trace + 状态 + 提醒 | 写日志失败不阻断主流程 |

关键：**2/4/6 是 LLM 的决策点，3/5/7 是代码的确定性步骤。** 这就是“Agent”和“固定工作流”的区别。

## 5. 状态机

```mermaid
stateDiagram-v2
    [*] --> created
    created --> profiling
    profiling --> reviewing : 信息够
    profiling --> waiting_user : 缺关键信息
    waiting_user --> profiling : 用户回答
    reviewing --> negotiating : 用户选择谈
    reviewing --> needs_human : 高风险/引用失败
    negotiating --> signed : 达成一致
    negotiating --> waiting_user : 等房东回复
    signed --> handover
    handover --> deposit
    deposit --> closed
    needs_human --> reviewing : 人工确认
    closed --> [*]
```

状态持久化的好处：用户可以隔几天回来继续，不用从头说一遍。

## 6. 数据模型

| 表 | 关键字段 | 作用 |
|---|---|---|
| `cases` | city, rent, deposit, term, status | 案件主表 |
| `documents` | type, path, text, parse_status | 合同/聊天/转账/照片 |
| `clauses` | doc_id, index, text, category | 切分后的条款 |
| `findings` | category, severity, quote, advice, law_refs | 审查结论 |
| `commitments` | speaker, topic, stance, timestamp, gaps | 聊天承诺 |
| `conflicts` | clause_index, commitment_id, level | 合同 vs 聊天 |
| `facts` | type, value, evidence_ids | 维修/押金/涨租等事实 |
| `artifacts` | type, content, version | 报告/条款/话术/催告函 |
| `messages` | role, content | 对话 |
| `reminders` | due_at, type, status | 续租/退租/押金提醒 |
| `runs` | step, tool, latency, tokens | Trace |
| `law_articles` | law_id, article, version, effective_from/to | 版本化法规库 |

## 7. 目标接口（设计，不是现有代码）

```python
class Tool(Protocol):
    name: str
    def run(self, ctx: CaseContext, **kwargs) -> ToolResult: ...

class Skill(Protocol):
    name: str
    def run(self, ctx: CaseContext, **kwargs) -> SkillResult: ...

class Policy(Protocol):
    def next_action(self, ctx: CaseContext, obs: Observation) -> Action: ...
```

这样换模型、换检索、换存储，都不用改上层。

## 8. 现在到哪了

| 模块 | 状态 |
|---|---|
| taxonomy / rules / report | ✅ 6 个单测 |
| 合同 vs 聊天冲突检测 | ✅ 5 个单测 |
| DeepSeek 客户端 | ✅ 6 个单测（mock）；真实调用待 Key |
| RAG / 法规库 | 🚧 11/26 |
| 编排 / Planner / 状态机 | 🚧 11/27 |
| Web / 部署 | 🚧 11/30 |
| 评测 / 证据页 | 🚧 12/2 |

全项目当前 **17 个单测通过**。

## 9. 三个设计决定

1. **单 Agent**：一个领域、一个用户、一条主线；多 Agent 只会增加延迟和故障点。
2. **LLM 判断，代码取证**：语义判断交给模型，切分/计算/检索/校验交给代码。
3. **MCP 后置**：先把闭环跑通，再把能力包成 MCP Server；它是生态适配，不是核心。

## 10. 什么时候拆多 Agent

只有出现下面两种情况才拆：

- 同时处理多份合同、多城市政策，需要并行和汇总；
- 谈判变成几天到几周的长会话，需要独立的“谈判 Agent”带自己的记忆。

现在不拆，是因为**一个 Agent 的闭环还没跑满**。先跑满，再谈扩展。
