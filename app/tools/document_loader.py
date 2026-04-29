from __future__ import annotations

from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader


async def load_upload(file: UploadFile) -> tuple[str, dict[str, str]]:
    suffix = Path(file.filename or "").suffix.lower()
    content = await file.read()
    if suffix == ".pdf":
        tmp = Path("data/uploads") / (file.filename or "upload.pdf")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(content)
        reader = PdfReader(str(tmp))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif suffix in {".txt", ".md", ".csv"}:
        text = content.decode("utf-8", errors="ignore")
    else:
        raise ValueError("Unsupported file type. Use .pdf, .txt, .md, or .csv.")
    metadata = {"title": file.filename or "Uploaded document", "source_type": "upload"}
    return text, metadata


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    normalized = " ".join(text.split())
    if not normalized:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        chunks.append(normalized[start:end])
        if end == len(normalized):
            break
        start = max(0, end - overlap)
    return chunks
