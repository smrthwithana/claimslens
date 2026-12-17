from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader

from app.config import get_settings

PDF_SIGNATURE = b"%PDF-"
EXTRACTOR_VERSION = "pypdf-7.4.0"


def normalize_filename(filename: str | None) -> str:
    candidate = Path(filename or "document.pdf").name.replace("\x00", "")
    if not candidate.lower().endswith(".pdf"):
        candidate = f"{candidate}.pdf"
    return candidate[:255] or "document.pdf"


async def read_pdf_upload(upload: UploadFile) -> tuple[bytes, str]:
    settings = get_settings()
    if upload.content_type != "application/pdf":
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Only PDF documents are supported")
    data = await upload.read(settings.document_max_bytes + 1)
    if len(data) > settings.document_max_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Document exceeds the configured size limit")
    if not data.startswith(PDF_SIGNATURE):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Document is not a valid PDF")
    return data, normalize_filename(upload.filename)


def content_hash(data: bytes) -> str:
    return sha256(data).hexdigest()


def private_storage_path(reference: str) -> Path:
    root = Path(get_settings().document_storage_dir).resolve()
    target = (root / reference).resolve()
    if target.parent != root:
        raise ValueError("Invalid private storage reference")
    return target


def extract_pdf(data: bytes) -> tuple[int, str]:
    reader = PdfReader(BytesIO(data))
    pages: list[str] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append(f"[Page {page_number}]\n{text.strip()}".strip())
    return len(reader.pages), "\n\n".join(pages)


def write_private_file(reference: str, data: bytes) -> None:
    root = Path(get_settings().document_storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    private_storage_path(reference).write_bytes(data)


def write_extracted_text(reference: str, text: str) -> None:
    root = Path(get_settings().document_storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    private_storage_path(reference).write_text(text, encoding="utf-8")

