const STEPS = [
  { n: "01", label: "上传合同" },
  { n: "02", label: "确认字段" },
  { n: "03", label: "风险报告" },
];

export default function StepBar({ step }) {
  return (
    <div className="stepbar" aria-label="进度">
      {STEPS.map((item, index) => (
        <div
          key={item.n}
          className={`step ${index === step ? "active" : ""} ${index < step ? "done" : ""}`}
        >
          <span className="step-num">{item.n}</span>
          <span className="step-label">{item.label}</span>
          {index < STEPS.length - 1 && <span className="step-line" />}
        </div>
      ))}
    </div>
  );
}
