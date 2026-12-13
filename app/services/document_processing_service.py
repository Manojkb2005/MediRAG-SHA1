import hashlib
import re
import uuid
from pathlib import Path

from fastapi import UploadFile
from pypdf import PdfReader
from docx import Document as DocxDocument


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_upload(filename: str, size: int, max_bytes: int) -> tuple[str, str]:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Use PDF, DOCX, or TXT.")
    if size <= 0:
        raise ValueError("Uploaded file is empty.")
    if size > max_bytes:
        raise ValueError("Uploaded file exceeds the configured size limit.")
    return suffix.lstrip("."), filename


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def store_upload(upload: UploadFile, patient_id: str, root: str) -> tuple[Path, str]:
    root_path = Path(root).resolve()
    patient_path = root_path / patient_id
    patient_path.mkdir(parents=True, exist_ok=True)
    suffix = Path(upload.filename or "").suffix.lower()
    destination = patient_path / f"{uuid.uuid4().hex}{suffix}"
    digest = hashlib.sha256()
    try:
        with destination.open("xb") as output:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return destination, digest.hexdigest()


def extract_text(path: Path) -> list[dict[str, object]]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages: list[dict[str, object]] = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = clean_text(page.extract_text() or "")
            if text:
                pages.append({"text": text, "page": page_number, "section": f"Page {page_number}"})
        return pages
    if suffix == ".docx":
        document = DocxDocument(str(path))
        sections: list[dict[str, object]] = []
        for index, paragraph in enumerate(document.paragraphs, start=1):
            text = clean_text(paragraph.text)
            if text:
                sections.append({"text": text, "page": None, "section": f"Paragraph {index}"})
        return sections
    if suffix == ".txt":
        text = clean_text(path.read_text(encoding="utf-8", errors="replace"))
        return [{"text": text, "page": None, "section": "Document"}] if text else []
    raise ValueError("Unsupported file type")


def chunk_text(pieces: list[dict[str, object]], chunk_size: int = 1000, overlap: int = 100) -> list[dict[str, object]]:
    chunks: list[dict[str, object]] = []
    for piece in pieces:
        text = str(piece["text"])
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append({
                "text": text[start:end].strip(),
                "page": piece["page"],
                "section": piece["section"],
            })
            if end >= len(text):
                break
            start = end - overlap
    return [chunk for chunk in chunks if chunk["text"]]
