import { useState } from "react";
import FindingCard from "../components/FindingCard";
import ScoreCard from "../components/ScoreCard";
import { negotiate } from "../api";

const FILTERS = [
  { id: "all", label: "全部" },
  { id: "high", label: "高" },
  { id: "medium", label: "中" },
  { id: "low", label: "低" },
];

const FOCUS_CATEGORIES = {
  押金退还: ["deposit"],
  提前退租: ["penalty", "term"],
  维修责任: ["repair"],
  水电物业费: ["utilities"],
  续租与转租: ["term", "sublet"],
};

const SEVERITY_ORDER = { high: 0, medium: 1, low: 2 };

const findingOf = (item) => item.finding || item;

export default function ReportPage({ report, onRestart, focus = [] }) {
  const data = report.report;
  const items = report.findings || [];
  const [filter, setFilter] = useState("all");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [copied, setCopied] = useState(null);
  const [messages, setMessages] = useState(null);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [messagesError, setMessagesError] = useState("");

  const focusCategories = new Set(
    focus.flatMap((label) => FOCUS_CATEGORIES[label] || [])
  );
  const ordered = [...items].sort((left, right) => {
    const leftSeverity = SEVERITY_ORDER[findingOf(left).severity] ?? 2;
    const rightSeverity = SEVERITY_ORDER[findingOf(right).severity] ?? 2;
    if (leftSeverity !== rightSeverity) return leftSeverity - rightSeverity;

    const leftFocus = focusCategories.has(findingOf(left).category_id) ? 0 : 1;
    const rightFocus = focusCategories.has(findingOf(right).category_id) ? 0 : 1;
    return leftFocus - rightFocus;
  });

  const filtered =
    filter === "all"
      ? ordered
      : ordered.filter((item) => findingOf(item).severity === filter);

  const firstItem = ordered.find((item) => findingOf(item).severity === "high");
  const firstHigh = firstItem ? findingOf(firstItem) : null;
  const actions =
    data.top_actions?.length > 0
      ? data.top_actions
      : ordered
          .filter((item) => findingOf(item).severity === "high")
          .slice(0, 3)
          .map((item) => findingOf(item).advice);

  const topic = actions[0] || firstHigh?.title || "几处条款";
  const law = firstHigh?.law_refs?.[0];
  const fallbackMessages = [
    {
      tone: "先礼",
      text: `您好，我看了合同，有几处想和您确认一下：${topic}。方便的话我们改一下，或者写进补充协议？`,
    },
    {
      tone: "明确",
      text: `根据${law || "民法典"}，${firstHigh?.reason || "这条对租客不太公平"}。我希望能改成：${
        firstHigh?.advice || "双方书面确认。"
      }`,
    },
    {
      tone: "退路",
      text: "如果这几处不能调整，我可能需要再考虑，或者把修改写成补充协议再签。",
    },
  ];
  const displayMessages = messages || fallbackMessages;

  async function copyMessage(text, index) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(index);
      setTimeout(() => setCopied(null), 1500);
    } catch {
      setCopied(null);
    }
  }

  async function openDrawer() {
    setDrawerOpen(true);
    if (messages || messagesLoading) return;

    setMessagesLoading(true);
    setMessagesError("");
    try {
      const data = await negotiate(
        items.map(findingOf),
        "让房东修改最关键的 2-3 条"
      );
      setMessages(data.messages);
    } catch {
      setMessagesError("在线话术生成失败，先用模板。");
    } finally {
      setMessagesLoading(false);
    }
  }

  return (
    <main className="container report-page">
      <div className="report-head">
        <div>
          <p className="eyebrow">第 3 步 · 风险报告</p>
          <h2>这份合同，先改这 3 条。</h2>
          <p className="muted">
            共 {items.length} 条，按严重度排序。每条都能回到合同原文和法条。
          </p>
        </div>
        <div className="report-actions no-print">
          <button type="button" className="btn btn-ghost" onClick={() => window.print()}>
            导出 / 打印
          </button>
          <button type="button" className="btn btn-text" onClick={onRestart}>
            重新上传
          </button>
        </div>
      </div>

      <ScoreCard report={data} />

      <div className="report-layout">
        <section>
          <div className="filters no-print">
            {FILTERS.map((item) => {
              const count =
                item.id === "all"
                  ? items.length
                  : items.filter((entry) => findingOf(entry).severity === item.id).length;
              return (
                <button
                  key={item.id}
                  type="button"
                  className={filter === item.id ? "filter active" : "filter"}
                  onClick={() => setFilter(item.id)}
                >
                  {item.label}
                  <span>{count}</span>
                </button>
              );
            })}
          </div>

          <div className="finding-list">
            {filtered.length === 0 ? (
              <div className="card card-pad empty">
                <strong>这一类暂时没有发现。</strong>
                <p>可以切换“全部”看其他风险，或重新上传一份合同。</p>
              </div>
            ) : (
              filtered.map((item, index) => (
                <FindingCard key={`${findingOf(item).category_id}-${index}`} item={item} />
              ))
            )}
          </div>
        </section>

        <aside className="report-side">
          <div className="card card-pad side-card">
            <p className="eyebrow">先做这 3 件事</p>
            {actions.length === 0 ? (
              <p className="muted">暂无明显高风险，先看中风险条款。</p>
            ) : (
              <ol className="action-list">
                {actions.slice(0, 3).map((action, index) => (
                  <li key={index}>
                    <span>{index + 1}</span>
                    <p>{action}</p>
                  </li>
                ))}
              </ol>
            )}
            <button
              type="button"
              className="btn btn-primary full no-print"
              onClick={openDrawer}
            >
              生成谈判话术
            </button>
          </div>

          <div className="card card-pad side-card">
            <p className="eyebrow">证据清单</p>
            <label className="evidence-item">
              <input type="checkbox" /> 押金/租金转账记录
            </label>
            <label className="evidence-item">
              <input type="checkbox" /> 房东承诺的聊天记录
            </label>
            <label className="evidence-item">
              <input type="checkbox" /> 交房时的照片/视频
            </label>
            <label className="evidence-item">
              <input type="checkbox" /> 水电燃气起始读数
            </label>
            <p className="micro">退租前把这些补齐，押金纠纷会好谈很多。</p>
          </div>

          <p className="disclaimer">
            本报告是风险提示，不是法律意见；高风险条款建议咨询律师或当地法律援助。
          </p>
        </aside>
      </div>

      {drawerOpen && (
        <>
          <div className="drawer-backdrop no-print" onClick={() => setDrawerOpen(false)} />
          <aside className="drawer no-print">
            <div className="drawer-head">
              <div>
                <p className="eyebrow">谈判话术</p>
                <h3>三条消息，复制就能发。</h3>
              </div>
              <button type="button" className="btn btn-text" onClick={() => setDrawerOpen(false)}>
                关闭
              </button>
            </div>
            <p className="micro">
              示例话术，基于当前报告生成；发之前请自己核对金额、条款和对方身份。
            </p>
            {messagesLoading && <p className="micro">正在生成更贴合的话术…</p>}
            {messagesError && <p className="form-error">{messagesError}</p>}
            {displayMessages.map((message, index) => (
              <div className="message" key={`${message.tone}-${index}`}>
                <div className="message-head">
                  <strong>{message.tone}</strong>
                  <button
                    type="button"
                    className="btn btn-text"
                    onClick={() => copyMessage(message.text, index)}
                  >
                    {copied === index ? "已复制" : "复制"}
                  </button>
                </div>
                <p>{message.text}</p>
              </div>
            ))}
          </aside>
        </>
      )}
    </main>
  );
}
