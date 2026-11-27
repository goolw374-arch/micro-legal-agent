"""FastAPI 后端：合同上传/OCR + 审查接口。"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, File, HTTPException, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from app.llm import LLMClient, LLMConfig, LLMConfigError, LLMError  # noqa: E402
from app.llm.config import load_dotenv  # noqa: E402
from app.review import ReviewConfig, review_contract  # noqa: E402
from app.review.negotiation import generate_negotiation  # noqa: E402

APP_TITLE = "安居签 API"
LAW_PATH = PROJECT_ROOT / "data/laws/national/civil_code.jsonl"
EXTRA_LAW_PATHS = tuple(
    path
    for path in (
        PROJECT_ROOT / "data/laws/national/housing_rental_regulation_2025.jsonl",
        PROJECT_ROOT / "data/laws/interpretations/contract_general_2023.jsonl",
        PROJECT_ROOT / "data/laws/interpretations/lease_2020.jsonl",
    )
    if path.exists()
)
LOCAL_LAW_PATHS = tuple(sorted((PROJECT_ROOT / "data/laws/local").glob("*.jsonl")))
LAW_PATHS = (LAW_PATH,) + EXTRA_LAW_PATHS + LOCAL_LAW_PATHS
UPLOAD_DIR = PROJECT_ROOT / "data/uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

OCR_PYTHON = Path(
    os.getenv(
        "OCR_PYTHON",
        str(
            PROJECT_ROOT
            / (".venv-ocr/Scripts/python.exe" if os.name == "nt" else ".venv-ocr/bin/python")
        ),
    )
)
OCR_SCRIPT = Path(os.getenv("OCR_SCRIPT", str(PROJECT_ROOT / "scripts/ocr_contract.py")))
CLEAN_SCRIPT = Path(os.getenv("CLEAN_SCRIPT", str(PROJECT_ROOT / "scripts/clean_ocr.py")))

app = FastAPI(title=APP_TITLE, version="0.1.0")

# 开发期默认允许所有来源；上线时设置 ALLOWED_ORIGINS=https://<qmuse-domain>
_origins_raw = os.getenv("ALLOWED_ORIGINS", "*").strip()
_origins = [item.strip() for item in _origins_raw.split(",") if item.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


class ReviewRequest(BaseModel):
    text: str = Field(min_length=20, description="合同正文")
    fields: dict = Field(default_factory=dict, description="已确认的月租/押金/租期")
    contract_id: str = Field(default="upload")
    focus: list[str] = Field(default_factory=list, description="专项审查重点")


class NegotiationRequest(BaseModel):
    findings: list[dict] = Field(default_factory=list, description="审查 finding 列表")
    goal: str = Field(default="让房东修改最关键的 2-3 条")


def _run_ocr(image_path: Path) -> str:
    if not OCR_PYTHON.exists() or not OCR_SCRIPT.exists():
        raise HTTPException(
            status_code=503,
            detail="OCR 环境未安装：需要 .venv-ocr 和 scripts/ocr_contract.py",
        )

    out_path = image_path.with_suffix(".ocr.txt")
    clean_path = image_path.with_suffix(".clean.txt")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [str(OCR_PYTHON), str(OCR_SCRIPT), str(image_path), "--out", str(out_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=180,
        env=env,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "未知错误")[-400:]
        raise HTTPException(status_code=500, detail=f"OCR 失败：{detail}")

    subprocess.run(
        [str(OCR_PYTHON), str(CLEAN_SCRIPT), str(out_path), "--out", str(clean_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=30,
        env=env,
    )

    target = clean_path if clean_path.exists() else out_path
    return target.read_text(encoding="utf-8")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "service": APP_TITLE}


@app.post("/api/ocr")
async def ocr(file: UploadFile = File(...)) -> dict:
    suffix = Path(file.filename or "").suffix.lower()
    allowed = {".jpg", ".jpeg", ".png", ".txt", ".md", ".pdf"}
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail="支持 jpg/png/txt/md/pdf")

    raw = await file.read()
    if len(raw) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件超过 15MB")

    stored_name = f"{uuid.uuid4().hex}{suffix}"
    stored_path = UPLOAD_DIR / stored_name
    stored_path.write_bytes(raw)

    image_url = None
    engine = "text"

    if suffix in {".txt", ".md"}:
        text = raw.decode("utf-8-sig", errors="ignore")
    elif suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise HTTPException(status_code=503, detail="PDF 解析未安装 pypdf") from exc
        reader = PdfReader(str(stored_path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        engine = "pypdf"
        if len(text) < 30:
            raise HTTPException(
                status_code=422,
                detail="PDF 没有文本层（扫描件），请导出为 jpg/png 再上传。",
            )
    else:
        text = _run_ocr(stored_path)
        image_url = f"/uploads/{stored_name}"
        engine = "rapidocr"

    if len(text.strip()) < 20:
        raise HTTPException(status_code=422, detail="没有识别到足够文字，请换清晰照片。")

    return {
        "text": text.strip(),
        "image_url": image_url,
        "filename": file.filename,
        "engine": engine,
    }


@app.post("/api/review")
def review(payload: ReviewRequest) -> dict:
    load_dotenv(PROJECT_ROOT / ".env")

    try:
        client = LLMClient(LLMConfig.from_env())
    except LLMConfigError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    config = ReviewConfig(
        law_path=LAW_PATH,
        law_paths=LAW_PATHS,
        top_k=4,
        retrieval_candidates=7,
        llm_rerank=False,
        grouped_retrieval=False,
        use_vector=False,
        rerank_limit=4,
        use_llm=True,
        focus=tuple(payload.focus),
    )
    try:
        result = review_contract(
            payload.text,
            contract_id=payload.contract_id,
            fields=payload.fields,
            client=client,
            config=config,
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"模型调用失败：{exc}") from exc

    return result.to_dict()


@app.post("/api/negotiate")
def negotiate(payload: NegotiationRequest) -> dict:
    load_dotenv(PROJECT_ROOT / ".env")
    try:
        client = LLMClient(LLMConfig.from_env())
    except LLMConfigError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return generate_negotiation(payload.findings, client, payload.goal)
