const SEVERITY = {
  high: { label: "高", cls: "high" },
  medium: { label: "中", cls: "medium" },
  low: { label: "低", cls: "low" },
};

export default function FindingCard({ item }) {
  const finding = item.finding || item;
  const severity = SEVERITY[finding.severity] || SEVERITY.low;
  const clause =
    finding.clause_index !== null && finding.clause_index !== undefined
      ? `第 ${finding.clause_index} 条`
      : "全文";

  return (
    <article className={`finding ${severity.cls}`}>
      <div className="finding-head">
        <span className={`severity ${severity.cls}`}>{severity.label}</span>
        <h3>{finding.title}</h3>
        <span className="clause-tag">{clause}</span>
      </div>

      {finding.quote && <blockquote className="finding-quote">{finding.quote}</blockquote>}

      <div className="finding-grid">
        <div>
          <h4>为什么是风险</h4>
          <p>{finding.reason || "—"}</p>
        </div>
        <div>
          <h4>怎么改</h4>
          <p>{finding.advice || "—"}</p>
        </div>
      </div>

      {finding.law_refs?.length > 0 && (
        <div className="law-row">
          {finding.law_refs.map((ref) => (
            <span className="law-chip" key={ref}>
              {ref}
              {item.citation_verified ? " ✓" : " ?"}
            </span>
          ))}
        </div>
      )}

      <div className="finding-foot">
        <span>来源：{item.source === "rule" ? "规则" : "模型"}</span>
        <span>置信度 {Math.round((item.confidence ?? 0) * 100)}%</span>
        {!item.support_verified && <span className="warn">原文待核对</span>}
      </div>
    </article>
  );
}
