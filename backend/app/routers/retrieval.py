from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import CurrentUser
from app.models import Claim, Document, DocumentChunk, DocumentVersion
from app.retrieval import LocalHashEmbeddingProvider
from app.schemas import RetrievalCitation, RetrievalRequest, RetrievalResponse

router = APIRouter(prefix="/api/v1/claims", tags=["retrieval"])


def _is_admin(user: CurrentUser) -> bool:
    return "admin" in {role.name for role in user.roles}


@router.post("/{claim_id}/retrieval", response_model=RetrievalResponse)
def retrieve(claim_id: str, payload: RetrievalRequest, user: CurrentUser, db: Session = Depends(get_db)) -> RetrievalResponse:
    claim = db.scalar(select(Claim).where(Claim.id == claim_id))
    if claim is None or (not _is_admin(user) and claim.owner_user_id != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    settings = get_settings()
    top_k = payload.topK or settings.retrieval_default_top_k
    if top_k > settings.retrieval_max_top_k:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="topK exceeds the configured limit")
    provider = LocalHashEmbeddingProvider(settings.embedding_dimension, settings.embedding_model_id)
    query_vector = provider.embed(payload.query)
    distance = DocumentChunk.embedding.cosine_distance(query_vector)
    rows = db.execute(
        select(DocumentChunk, DocumentVersion, Document, distance.label("distance"))
        .join(DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .where(Document.claim_id == claim.id)
        .order_by(distance)
        .limit(top_k)
    ).all()
    results = []
    for chunk, version, document, distance_value in rows:
        score = 1.0 - float(distance_value)
        results.append(RetrievalCitation(documentId=document.id, documentVersionId=version.id, pageNumber=chunk.page_number, chunkOrdinal=chunk.ordinal, similarityScore=round(max(-1.0, min(1.0, score)), 6), snippet=chunk.text[:500], embeddingModelId=chunk.embedding_model_id))
    return RetrievalResponse(query=payload.query, results=results)
