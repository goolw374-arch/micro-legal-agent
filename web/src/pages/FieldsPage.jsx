import { useState } from "react";

const EMPTY = {
  rent_monthly: "",
  deposit: "",
  lease_start: "",
  lease_end: "",
};

export default function FieldsPage({
  text,
  imageUrl,
  presetFields,
  onBack,
  onConfirm,
  loading,
  error,
}) {
  const [showText, setShowText] = useState(!imageUrl);
  const [fields, setFields] = useState(() => {
    const source = presetFields || {};
    return {
      rent_monthly: source.rent_monthly != null ? String(source.rent_monthly) : "",
      deposit: source.deposit != null ? String(source.deposit) : "",
      lease_start: source.lease_start || "",
      lease_end: source.lease_end || "",
    };
  });
  const [checked, setChecked] = useState(false);
  const [localError, setLocalError] = useState("");

  function setField(key, value) {
    setFields((prev) => ({ ...prev, [key]: value }));
    setLocalError("");
  }

  const rent = Number(fields.rent_monthly);
  const deposit = Number(fields.deposit);
  const valid =
    rent > 0 &&
    deposit >= 0 &&
    fields.lease_start &&
    fields.lease_end &&
    fields.lease_start < fields.lease_end &&
    checked;

  function submit(event) {
    event.preventDefault();
    if (!fields.lease_start || !fields.lease_end || fields.lease_start >= fields.lease_end) {
      setLocalError("租期起止日期不正确：起租日必须早于到期日。");
      return;
    }
    if (!(rent > 0)) {
      setLocalError("月租必须大于 0。");
      return;
    }
    if (!checked) {
      setLocalError("请先确认以上信息与合同原件一致。");
      return;
    }
    onConfirm({
      ...fields,
      rent_monthly: rent,
      deposit,
      verified: true,
      confirmed_at: new Date().toISOString(),
    });
  }

  return (
    <main className="container">
      <div className="confirm-head">
        <div>
          <p className="eyebrow">第 2 步 · 字段确认</p>
          <h2>先确认 3 个数字，再看报告。</h2>
          <p className="muted">
            手写金额 OCR 容易看错。姓名、电话、身份证不需要确认，也不会进入模型。
          </p>
        </div>
        <button type="button" className="btn btn-text" onClick={onBack}>
          ← 重新上传
        </button>
      </div>

      <div className="confirm-layout">
        <section className="card contract-pane">
          <div className="pane-head">
            <span>{imageUrl && !showText ? "合同原件" : "合同原文"}</span>
            <div className="pane-actions">
              {imageUrl && (
                <button
                  type="button"
                  className="btn btn-text"
                  onClick={() => setShowText((value) => !value)}
                >
                  {showText ? "看原件" : "看文字"}
                </button>
              )}
              <span className="micro">{text.length} 字 · 本地解析</span>
            </div>
          </div>
          {imageUrl && !showText ? (
            <img
              className="contract-image"
              src={imageUrl}
              alt="合同原件"
              onError={() => setShowText(true)}
            />
          ) : (
            <pre className="contract-pre">{text}</pre>
          )}
        </section>

        <form className="card card-pad fields-pane" onSubmit={submit}>
          <div className="field">
            <label htmlFor="rent">月租</label>
            <div className="input-wrap">
              <input
                id="rent"
                type="number"
                min="0"
                step="1"
                value={fields.rent_monthly}
                onChange={(event) => setField("rent_monthly", event.target.value)}
                placeholder="例如 1500"
              />
              <span className="unit">元 / 月</span>
            </div>
            <p className="field-hint">在第 2 条“房屋租金”附近，和大写金额对一遍。</p>
          </div>

          <div className="field">
            <label htmlFor="deposit">押金</label>
            <div className="input-wrap">
              <input
                id="deposit"
                type="number"
                min="0"
                step="1"
                value={fields.deposit}
                onChange={(event) => setField("deposit", event.target.value)}
                placeholder="例如 1500"
              />
              <span className="unit">元</span>
            </div>
            <p className="field-hint">
              当前约为月租的{" "}
              <strong>{rent > 0 && deposit >= 0 ? (deposit / rent).toFixed(1) : "—"}</strong> 个月。
            </p>
          </div>

          <div className="field">
            <label>租期</label>
            <div className="date-row">
              <input
                type="date"
                value={fields.lease_start}
                onChange={(event) => setField("lease_start", event.target.value)}
                aria-label="起租日"
              />
              <span className="date-sep">至</span>
              <input
                type="date"
                value={fields.lease_end}
                onChange={(event) => setField("lease_end", event.target.value)}
                aria-label="到期日"
              />
            </div>
            <p className="field-hint">重点看年份和月份；短租 3 个月不要看成 1 年。</p>
          </div>

          <label className="checkline">
            <input
              type="checkbox"
              checked={checked}
              onChange={(event) => setChecked(event.target.checked)}
            />
            <span>以上信息与合同原件一致；我知道这是风险提示，不是法律意见。</span>
          </label>

          {(localError || error) && <p className="form-error">{localError || error}</p>}

          <div className="form-actions">
            <button type="button" className="btn btn-ghost" onClick={onBack} disabled={loading}>
              返回
            </button>
            <button type="submit" className="btn btn-primary" disabled={!valid || loading}>
              {loading ? "正在检索法条并审查…" : "确认并生成报告"}
            </button>
          </div>

          <p className="micro">
            确认后会调用 DeepSeek 做条款判断；发送的是条款文本和脱敏字段，不含姓名、电话、身份证。
          </p>
        </form>
      </div>
    </main>
  );
}
