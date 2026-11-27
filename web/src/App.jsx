import { useState } from "react";
import StepBar from "./components/StepBar";
import ContractMark from "./components/ContractMark";
import ErrorBoundary from "./components/ErrorBoundary";
import { assetUrl, ocrContract, reviewContract } from "./api";
import { DEMO_REPORT } from "./demoReport";
import FieldsPage from "./pages/FieldsPage";
import ReportPage from "./pages/ReportPage";
import UploadPage from "./pages/UploadPage";
import { SAMPLE_FIELDS, SAMPLE_TEXT } from "./sample";

const DEMO = new URLSearchParams(window.location.search).get("demo");

export default function App() {
  const [step, setStep] = useState(DEMO === "report" ? 2 : DEMO === "fields" ? 1 : 0);
  const [text, setText] = useState(DEMO ? SAMPLE_TEXT : "");
  const [presetFields, setPresetFields] = useState(DEMO ? SAMPLE_FIELDS : null);
  const [report, setReport] = useState(DEMO === "report" ? DEMO_REPORT : null);
  const [imageUrl, setImageUrl] = useState("");
  const [focus, setFocus] = useState(["押金退还", "提前退租", "维修责任"]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function toggleFocus(label) {
    setFocus((current) =>
      current.includes(label)
        ? current.filter((item) => item !== label)
        : [...current, label]
    );
  }

  function startReview(nextText, fields) {
    setText(nextText);
    setPresetFields(fields || null);
    setImageUrl("");
    setError("");
    setStep(1);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleOcr(file) {
    return handleOcrFiles([file]);
  }

  async function handleOcrFiles(files) {
    const list = Array.from(files || []).filter(Boolean);
    if (!list.length) return null;

    setLoading(true);
    setError("");
    try {
      const texts = [];
      let firstImage = "";
      for (let index = 0; index < list.length; index += 1) {
        const data = await ocrContract(list[index]);
        if (data.text) {
          texts.push(list.length > 1 ? `【第 ${index + 1} 页】\n${data.text}` : data.text);
        }
        if (!firstImage && data.image_url) {
          firstImage = assetUrl(data.image_url);
        }
        setText(texts.join("\n\n"));
      }
      setImageUrl(firstImage);
      return { text: texts.join("\n\n"), image_url: firstImage };
    } catch (err) {
      setError(err.message || "识别失败：请换一张更清晰的合同照片。");
      throw err;
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm(fields) {
    setLoading(true);
    setError("");
    try {
      const data = await reviewContract(text, fields, focus);
      setReport(data);
      setStep(2);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(err.message || "生成失败：请确认后端已启动。");
    } finally {
      setLoading(false);
    }
  }

  function restart() {
    setStep(0);
    setText("");
    setPresetFields(null);
    setReport(null);
    setImageUrl("");
    setError("");
    setLoading(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <ErrorBoundary>
      <div className="app">
      <header className="nav no-print">
        <div className="nav-inner">
          <button type="button" className="brand" onClick={restart}>
            <ContractMark className="brand-mark" />
            <span className="brand-text">
              安居签
              <small>租房合同体检</small>
            </span>
          </button>
          <div className="nav-right">
            <span className="nav-badge">14 类风险 · 法条可追溯</span>
          </div>
        </div>
      </header>

      <StepBar step={step} />

      {step === 0 && (
        <UploadPage
          text={text}
          onTextChange={setText}
          onNext={startReview}
          onOcr={handleOcr}
          onOcrFiles={handleOcrFiles}
          loading={loading}
          error={error}
          focus={focus}
          onToggleFocus={toggleFocus}
        />
      )}

      {step === 1 && (
        <FieldsPage
          text={text}
          imageUrl={imageUrl}
          presetFields={presetFields}
          onBack={() => setStep(0)}
          onConfirm={handleConfirm}
          loading={loading}
          error={error}
        />
      )}

      {step === 2 && report && (
        <ReportPage report={report} onRestart={restart} focus={focus} />
      )}

      <footer className="footer no-print">
        <span>安居签 · 租房合同体检 Agent</span>
        <span>风险提示，不构成法律意见</span>
      </footer>
      </div>
    </ErrorBoundary>
  );
}
