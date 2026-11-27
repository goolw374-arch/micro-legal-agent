"""文档读取：txt / md / docx / pdf。

MVP 先支持 txt / docx；pdf 需要 pypdf，扫描件需要 OCR/VLM（第二阶段）。
"""

from __future__ import annotations

from pathlib import Path


def load_text(path: str | Path) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在：{path}")

    suffix = path.suffix.lower()

    if suffix in {".txt", ".md", ".markdown"}:
        return path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".docx":
        try:
            from docx import Document  # python-docx
        except ImportError as exc:  # pragma: no cover - 取决于环境
            raise RuntimeError(
                "DOCX 解析需要安装 python-docx：pip install python-docx"
            ) from exc

        doc = Document(str(path))
        parts: list[str] = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)

    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover - 取决于环境
            raise RuntimeError(
                "PDF 解析需要安装 pypdf：pip install pypdf。"
                "扫描件还需要 OCR/VLM，见 README 的「扫描件」一节。"
            ) from exc

        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)

    raise ValueError(f"暂不支持的文件类型：{suffix}（支持 .txt/.md/.docx/.pdf）")
