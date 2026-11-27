import { useState } from "react";
import ContractMark from "../components/ContractMark";
import { SAMPLE_FIELDS, SAMPLE_TEXT } from "../sample";

const ACCEPT = ".jpg,.jpeg,.png,.pdf,.txt,.md";

const FOCUS_OPTIONS = [
  { label: "押金退还", desc: "扣款范围、退还时限" },
  { label: "提前退租", desc: "违约金、通知期" },
  { label: "维修责任", desc: "谁出钱、几时修" },
  { label: "水电物业费", desc: "结算方式、分摊" },
  { label: "续租与转租", desc: "优先承租、二房东" },
];

export default function UploadPage({
  text,
  onTextChange,
  onNext,
  onOcr,
  loading,
  error,
  focus,
  onToggleFocus,
  onOcrFiles,
}) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [localError, setLocalError] = useState("");
  const [dragOver, setDragOver] = useState(false);

  async function walkEntry(entry, out) {
    if (entry.isFile) {
      const next = await new Promise((resolve, reject) => entry.file(resolve, reject));
      out.push(next);
      return;
    }
    if (entry.isDirectory) {
      const reader = entry.createReader();
      while (true) {
        const batch = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
        if (!batch.length) break;
        for (const child of batch) await walkEntry(child, out);
      }
    }
  }

  async function filesFromDataTransfer(dataTransfer) {
    const items = [...(dataTransfer.items || [])];
    if (!items.length) return [...(dataTransfer.files || [])];
    const out = [];
    for (const item of items) {
      const entry = item.webkitGetAsEntry?.();
      if (entry) {
        await walkEntry(entry, out);
      } else {
        const next = item.getAsFile?.();
        if (next) out.push(next);
      }
    }
    return out;
  }

  async function handleFiles(fileList) {
    const files = Array.from(fileList || [])
      .filter((item) => /\.(jpg|jpeg|png|pdf|txt|md)$/i.test(item.name))
      .sort((left, right) =>
        left.name.localeCompare(right.name, undefined, { numeric: true })
      );

    if (!files.length) {
      setLocalError("支持 jpg / png / pdf / txt / md。");
      return;
    }

    setFile(files[0]);
    setPreview(
      files.length === 1 && files[0].type.startsWith("image/")
        ? URL.createObjectURL(files[0])
        : ""
    );
    setLocalError("");
    try {
      await onOcrFiles(files);
    } catch {
      // 错误由 App 统一展示，文件保留，可点“照片识别”重试
    }
  }

  function handleFile(event) {
    handleFiles(event.target.files);
  }

  async function handleDrop(event) {
    event.preventDefault();
    setDragOver(false);
    const files = await filesFromDataTransfer(event.dataTransfer);
    await handleFiles(files);
  }

  async function retryOcr() {
    if (!file) {
      setLocalError("先拍摄或选择合同照片。");
      return;
    }
    setLocalError("");
    try {
      await onOcr(file);
    } catch {
      // 同上
    }
  }

  function start() {
    if (text.trim().length < 50) {
      setLocalError("先拍照识别或粘贴合同，至少 50 个字。");
      return;
    }
    onNext(text.trim(), null);
  }

  const ready = text.trim().length >= 50;

  return (
    <main className="container">
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">签约前必读 · 租房合同体检</p>
          <h1>
            签之前，
            <br />
            先看清<span className="headline-mark">每一条</span>。
          </h1>
          <p className="hero-sub">
            上传房东发来的合同，按高、中、低风险列出问题条款；每条都给出能写进补充协议的改法。
          </p>
          <div className="trust-row">
            <span>拍照识别</span>
            <span>姓名不进模型</span>
            <span>法条可追溯</span>
          </div>
        </div>

        <aside className="trust-card">
          <div className="trust-head">
            <p className="eyebrow light">为什么可信</p>
            <ContractMark className="trust-mark" />
          </div>
          <ol>
            <li>
              <strong>先确认，再分析</strong>
              <span>月租、押金、租期由你核对，避免 OCR 错字带偏结论。</span>
            </li>
            <li>
              <strong>每条都能对上原文</strong>
              <span>不是“AI 说有问题”，而是“第 3 条这句有问题”。</span>
            </li>
            <li>
              <strong>不替你做决定</strong>
              <span>只给风险、修改建议和谈判话术，签不签由你。</span>
            </li>
          </ol>
          <div className="tag-cloud">
            <span>押金</span>
            <span>维修</span>
            <span>转租</span>
            <span>违约金</span>
            <span>交接</span>
            <span>争议解决</span>
          </div>
        </aside>
      </section>

      <section className="upload-grid">
        <div
          className={dragOver ? "card card-pad upload-card drag-over" : "card card-pad upload-card"}
          onDragOver={(event) => {
            event.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
        >
          <div className="section-head">
            <span>合同照片</span>
            <span>{file ? file.name : "支持 jpg / png / pdf"}</span>
          </div>

          {file ? (
            <div className="file-preview">
              {preview ? (
                <img src={preview} alt="合同预览" />
              ) : (
                <div className="file-placeholder">PDF / 文本文件</div>
              )}
              <div className="file-meta">
                <div>
                  <strong>{file.name}</strong>
                  <span>{(file.size / 1024 / 1024).toFixed(1)} MB</span>
                </div>
                <label className="btn btn-ghost">
                  重新拍摄
                  <input type="file" accept={ACCEPT} capture="environment" onChange={handleFile} />
                </label>
              </div>
            </div>
          ) : (
            <label className="camera-card">
              <input type="file" accept={ACCEPT} capture="environment" onChange={handleFile} />
              <span className="camera-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
                  <path d="M4 7.5h3.2L9 5.5h6l1.8 2H20v11H4z" strokeLinejoin="round" />
                  <circle cx="12" cy="13" r="3.4" />
                </svg>
              </span>
              <div className="camera-copy">
                <strong>拍摄或上传合同照片</strong>
                <p>整页拍平、光线均匀，识别更准。支持整页照片、截图与 PDF。</p>
                <div className="camera-checks">
                  <span>✓ 自动转文字</span>
                  <span>✓ 文字可编辑</span>
                  <span>✓ 本地识别</span>
                </div>
              </div>
              <span className="camera-arrow" aria-hidden="true">
                →
              </span>
            </label>
          )}

          <div className="camera-secondary">
            <label className="btn btn-ghost">
              从相册 / 文件选择
              <input type="file" accept={ACCEPT} multiple onChange={handleFile} />
            </label>
            <span className="micro">支持 jpg / png / pdf / txt / md</span>
          </div>

          <p className="drop-hint">
            也可以把合同图片/文件夹直接拖进来，按文件名顺序识别。
          </p>

          <div className="section-head second">
            <span>合同原文</span>
            <button
              type="button"
              className="btn btn-text"
              onClick={retryOcr}
              disabled={!file || loading}
            >
              {loading ? "识别中…" : "照片识别"}
            </button>
          </div>

          <textarea
            className="textarea contract-textarea"
            value={text}
            onChange={(event) => {
              onTextChange(event.target.value);
              setLocalError("");
            }}
            placeholder="拍照识别后，文字会出现在这里，可以直接修改。也可以把房东发来的电子版合同整段粘贴进来……"
          />

          <div className="text-foot">
            <button
              type="button"
              className="text-link"
              onClick={() => onTextChange(SAMPLE_TEXT)}
            >
              填入示例合同
            </button>
            <span>{text.length} / 12000</span>
          </div>

          {(localError || error) && <p className="form-error">{localError || error}</p>}

          <div className="focus-block">
            <div className="focus-head">
              <div>
                <p className="eyebrow">专项审查</p>
                <p className="micro">优先看这些；只影响报告排序，不会漏掉其他高风险。</p>
              </div>
              <span className="focus-count">已选 {focus.length}</span>
            </div>
            <div className="focus-grid">
              {FOCUS_OPTIONS.map((item) => {
                const active = focus.includes(item.label);
                return (
                  <button
                    type="button"
                    key={item.label}
                    className={active ? "focus-chip active" : "focus-chip"}
                    onClick={() => onToggleFocus(item.label)}
                  >
                    <span className="focus-check">{active ? "✓" : ""}</span>
                    <strong>{item.label}</strong>
                    <small>{item.desc}</small>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="upload-actions">
            <button
              type="button"
              className="btn btn-primary"
              onClick={start}
              disabled={!ready || loading}
            >
              {ready ? "开始审查" : "拍照或粘贴合同后开始审查"}
            </button>
            <button
              type="button"
              className="btn btn-text"
              onClick={() => onNext(SAMPLE_TEXT, SAMPLE_FIELDS)}
            >
              用示例直接看报告
            </button>
          </div>

          <p className="privacy-line">
            <span className="verified-dot" />
            合同内容仅用于本次审查，不会公开展示；姓名、身份证、电话不进入模型。
          </p>
        </div>

        <div className="card card-pad">
          <p className="eyebrow">你会得到什么</p>
          <div className="outcome-list">
            <div>
              <span className="outcome-num">01</span>
              <div>
                <strong>一份风险清单</strong>
                <p>按高/中/低排序，直接告诉你先改哪几条。</p>
              </div>
            </div>
            <div>
              <span className="outcome-num">02</span>
              <div>
                <strong>每条都有原文和法条</strong>
                <p>点开就能看到合同原句，不用在 20 页里翻。</p>
              </div>
            </div>
            <div>
              <span className="outcome-num">03</span>
              <div>
                <strong>可以直接发的话术</strong>
                <p>先礼、明确、退路三条，复制就能发给房东。</p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
