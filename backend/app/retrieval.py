import hashlib
import math
import re
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import DocumentChunk, DocumentVersion

PAGE_PATTERN = re.compile(r"\[Page (?P<page>\d+)\]\s*(?P<text>.*?)(?=\n\n\[Page \d+\]|\Z)", re.DOTALL)
WORD_PATTERN = re.compile(r"[\w']+", re.UNICODE)


class EmbeddingProvider(Protocol):
    model_id: str
    dimension: int

    def embed(self, text: str) -> list[float]: ...


class LocalHashEmbeddingProvider:
    def __init__(self, dimension: int, model_id: str) -> None:
        self.dimension = dimension
        self.model_id = model_id

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for token in WORD_PATTERN.findall(text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimension
            vector[index] += -1.0 if digest[4] & 1 else 1.0
        magnitude = math.sqrt(sum(value * value for value in vector))
        return [value / magnitude for value in vector] if magnitude else vector


@dataclass(frozen=True)
class ChunkInput:
    page_number: int
    ordinal: int
    text: str

    @property
    def token_estimate(self) -> int:
        return len(WORD_PATTERN.findall(self.text))


def chunk_pages(extracted_text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[ChunkInput]:
    settings = get_settings()
    size = chunk_size or settings.retrieval_chunk_size
    overlap_size = overlap if overlap is not None else settings.retrieval_chunk_overlap
    if size <= 0 or overlap_size < 0 or overlap_size >= size:
        raise ValueError("Invalid chunk configuration")
    chunks: list[ChunkInput] = []
    for page_match in PAGE_PATTERN.finditer(extracted_text):
        page_number = int(page_match.group("page"))
        words = page_match.group("text").strip().split()
        if not words:
            continue
        start = 0
        while start < len(words):
            end = min(len(words), start + size)
            chunks.append(ChunkInput(page_number=page_number, ordinal=len(chunks), text=" ".join(words[start:end])))
            if end == len(words):
                break
            start = end - overlap_size
    return chunks


def index_document_version(db: Session, version: DocumentVersion, extracted_text: str, provider: EmbeddingProvider | None = None) -> int:
    settings = get_settings()
    embedding_provider = provider or LocalHashEmbeddingProvider(settings.embedding_dimension, settings.embedding_model_id)
    existing = db.scalar(select(DocumentChunk.id).where(DocumentChunk.document_version_id == version.id).limit(1))
    if existing:
        return db.query(DocumentChunk).filter(DocumentChunk.document_version_id == version.id).count()
    chunks = chunk_pages(extracted_text)
    for chunk in chunks:
        db.add(DocumentChunk(document_version_id=version.id, page_number=chunk.page_number, ordinal=chunk.ordinal, text=chunk.text, token_estimate=chunk.token_estimate, embedding_model_id=embedding_provider.model_id, embedding=embedding_provider.embed(chunk.text)))
    return len(chunks)
