# 技术栈逐项解释

> 这 8 个词不是 8 个孤立的工具，是一条流水线上的 8 个工位。

```
用户问题
  │
  ├─ BM25（关键词）──┐
  ├─ 向量（语义）────┴─→ 候选 20 条
  │                         │
  │                     重排（精读）→ top 5
  │                         │
  │                     Agent 编排（决定下一步）
  │                         │
  │                     LLM 判断 + 引用
  │                         │
  │                     引用校验器（查真伪）
  │                         │
  │                     FastAPI（HTTP 接口）
  │                         │
  └────────────────── React（页面）← QMuse（托管）
```

## 1. BM25：关键词检索

**一句话**：SQL `LIKE` 的升级版，按“词出现得多不多、稀不稀有、文档长不长”打分。

**类比**：图书馆的卡片目录。你搜“维修 出租人”，它把同时出现这两个词的卡片挑出来，稀有词权重更高。

**打分直觉**：

```
score = Σ IDF(词) × 词频因子 × 长度惩罚
```

- 词出现越多，分越高（TF）；
- 词越稀有，分越高（IDF）；
- 长文档要打折，避免“长文占便宜”。

**在安居签里**：对 32 条法条建倒排索引，query 分词后打分。中文先分词（jieba）或按 2-gram。

**优点**：精确词强（“第 712 条”“押金”“转租”）、快、不需要模型。
**缺点**：换个说法就漏（“房东不修空调” vs “出租人维修义务”）。

## 2. 向量检索：语义检索

**一句话**：把文字变成一串数字（向量），语义相近的向量距离近。

**类比**：一张“语义地图”。“房东不修空调”和“出租人应当履行维修义务”字面不像，但在地图上离得很近。

**怎么做**：

1. 用 embedding 模型把每条法条编码成向量；
2. 把 query 也编码成向量；
3. 算余弦相似度，取 top-k。

```python
q = embed("房东不修空调怎么办")
scores = [cosine(q, article.vector) for article in articles]
top = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:5]
```

**优点**：同义、改写、口语化。
**缺点**：精确条号会被“语义平均”掉；依赖 embedding 模型和切块质量。

**在安居签里**：和 BM25 并行跑，再用 RRF 融合排名。

## 3. 重排：精读

**一句话**：第一轮召回是粗筛，重排是精读。

**类比**：招聘先筛 100 份简历（BM25/向量），再面试 10 个（重排）。

**区别**：

| | 双塔（bi-encoder） | 交叉（cross-encoder） |
|---|---|---|
| 怎么算 | query 和 doc 分别编码，再算相似度 | 把 query+doc 拼在一起，模型直接打分 |
| 速度 | 快，可离线建索引 | 慢，每次都要跑模型 |
| 精度 | 粗 | 细 |

**在安居签里**：候选 20 条 → `bge-reranker` 精排 → 取 5 条给 LLM。

**取舍**：32 条法条可以先不重排；上到几百条再开，否则只是增加延迟。

## 4. 引用校验器：事实核查员

**一句话**：专门检查模型引用的“脚注警察”。

**它查四件事**：

1. 条文存在吗？（`article_id` 在语料里）
2. 版本有效吗？（合同签订日落在 `effective_from/to` 之间）
3. 引文对得上吗？（quote 是原文子串）
4. 条文支持结论吗？（关键词/蕴含检查；复杂判断交人工）

```python
def verify(citation, contract_date, corpus):
    article = corpus.get(citation.article_id)
    if not article:
        return False, "not_found"
    if not (article.effective_from <= contract_date < (article.effective_to or date.max)):
        return False, "version_mismatch"
    if citation.quote not in article.text:
        return False, "quote_mismatch"
    return True, "ok"
```

**例子**：模型说“第 713 条规定出租人必须维修”——713 讲的是承租人请求维修、费用负担，不是义务本身；校验器发现引文对不上，删除引用。

**在安居签里**：不通过 → 删引用 → 降级为“经验建议” → 仍不通过就标“待核实”。

## 5. Agent 编排：项目经理

**一句话**：决定“下一步做什么、调哪个工具、什么时候问用户、什么时候停”的那层代码。

**它包含**：

- **状态机**：`profiling → reviewing → negotiating → signed`；
- **Planner**：这一轮审哪几类、要不要追问；
- **Tool Router**：调解析、检索、工商核验；
- **记忆**：对话、案件、用户偏好；
- **护栏**：高风险确认、免责、失败降级。

**没有它**：就是固定脚本（解析 → 审查 → 报告），一步不能变。
**有它**：发现缺失条款会追问；房东拒绝会换谈判策略；工具失败会降级。

**在安居签里**：单 Agent + 状态机，LLM 只在阶段内做判断。

## 6. FastAPI：后端接口

**一句话**：Python 的 Web 框架，把函数变成 HTTP 接口。

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class AnalyzeRequest(BaseModel):
    contract_text: str
    city: str = "杭州"

@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    return {"score": 36, "findings": []}
```

**它解决**：前端怎么调后端、参数怎么校验、接口文档在哪。

- 自动校验（Pydantic）；
- 自动生成 `/docs`；
- 异步支持；
- 比 Flask 更适合 JSON API。

**在安居签里**：`/api/analyze`、`/api/conflict`、`/api/negotiate` 三个接口。

## 7. React：前端页面

**一句话**：用组件和状态搭页面的 JavaScript 库。

```jsx
function ReportPage() {
  const [report, setReport] = useState(null);

  useEffect(() => {
    fetch("/api/analyze", { method: "POST", body: JSON.stringify(payload) })
      .then((res) => res.json())
      .then(setReport);
  }, []);

  return report ? <Report data={report} /> : <Loading />;
}
```

**它解决**：上传、报告、聊天冲突三个页面的交互；不用每次刷新整页。

**为什么是 React**：QMuse 只支持 React + Vite；不是技术偏好，是提交入口要求。

## 8. QMuse：托管与发布

**一句话**：蚂蚁的 AI 原生应用平台，托管 React 应用，提供云数据库/存储/云函数，CLI 导入发布，给公网 URL。

**类比**：类似 Vercel/Netlify，但在蚂蚁生态里，也是这次比赛的提交入口。

```bash
npm install -g @qmuse/qmuse-cli@latest
qmuse login
qmuse space list
qmuse import .
qmuse deploy --version 1
```

**在安居签里**：React 前端托管 QMuse；Python 后端在 VPS；前端通过 HTTPS 调后端。

**为什么不选支付宝开放平台**：那条路是支付宝小程序，要 ICP 备案 + 提审 + 上架，10 天不够。

## 9. 现在到哪了

| 技术 | 状态 | 时间 |
|---|---|---|
| BM25 | 🚧 | 11/26 |
| 向量检索 | 🚧 | 11/26 |
| 重排 | 🚧（可选） | 11/26 |
| 引用校验器 | 🚧 | 11/27 |
| Agent 编排 | 🚧 | 11/27 |
| FastAPI | 🚧 | 11/27 |
| React | 🚧 | 11/27–11/28 |
| QMuse | 🚧 | 11/29 |

**已落地的是**：Python 规则、证据冲突、奖励函数、法规语料（32 条）、DeepSeek 客户端。上面 8 个是接下来 4 天要接的。

## 10. 一句话

> **BM25 和向量负责“找到”，重排负责“选准”，Agent 编排负责“决定”，引用校验负责“验真”，FastAPI/React/QMuse 负责“让人用上”。**
