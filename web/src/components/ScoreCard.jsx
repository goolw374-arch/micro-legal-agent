export default function ScoreCard({ report }) {
  const { score, grade, counts } = report;
  const title =
    grade === "A"
      ? "整体较稳"
      : grade === "B"
      ? "有几处要改"
      : grade === "C"
      ? "风险偏多"
      : "建议重谈";

  return (
    <section className="score-card card">
      <div className="score-ring" style={{ "--score": `${score}%` }}>
        <div className="score-inner">
          <strong>{score}</strong>
          <span>{grade}</span>
        </div>
      </div>

      <div className="score-meta">
        <p className="eyebrow">合同风险分</p>
        <h2>{title}</h2>
        <div className="count-row">
          <span className="count-chip high">高 {counts.high}</span>
          <span className="count-chip medium">中 {counts.medium}</span>
          <span className="count-chip low">低 {counts.low}</span>
        </div>
      </div>

      <div className="score-note">
        <span className="verified-dot" />
        <strong>字段已确认</strong>
        <p>分数只做风险相对分，不是法律意见。</p>
      </div>
    </section>
  );
}
