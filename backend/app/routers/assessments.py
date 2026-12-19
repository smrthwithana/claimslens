from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis import AnalysisEvidence, LocalRulesAnalysisProvider
from app.config import get_settings
from app.database import get_db
from app.dependencies import CurrentUser
from app.models import Assessment, AssessmentEvidence, AuditEvent, Claim
from app.retrieval import RetrievedChunk, retrieve_chunks
from app.schemas import AssessmentCreateRequest, AssessmentFinding, AssessmentResponse, RetrievalCitation

router = APIRouter(tags=["assessments"])


def _is_admin(user: CurrentUser) -> bool:
    return "admin" in {role.name for role in user.roles}


def _authorized_claim(claim_id: str, user: CurrentUser, db: Session) -> Claim:
    claim = db.scalar(select(Claim).where(Claim.id == claim_id))
    if claim is None or (not _is_admin(user) and claim.owner_user_id != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


def _citation_from_dict(value: dict) -> RetrievalCitation:
    return RetrievalCitation.model_validate(value)


def _response(assessment: Assessment) -> AssessmentResponse:
    result = assessment.result_json or {}
    return AssessmentResponse(id=assessment.id, claimId=assessment.claim_id, status=assessment.status, providerId=assessment.provider_id, promptVersion=assessment.prompt_version, uncertainty=assessment.uncertainty, summary=result.get("summary", ""), insufficientEvidence=result.get("insufficientEvidence", False), findings=[AssessmentFinding(category=item["category"], severity=item["severity"], title=item["title"], explanation=item["explanation"], recommendation=item["recommendation"], citations=[_citation_from_dict(citation) for citation in item.get("citations", [])]) for item in result.get("findings", [])])


def _analysis_evidence(item: RetrievedChunk) -> AnalysisEvidence:
    return AnalysisEvidence(document_id=str(item.document.id), document_version_id=str(item.version.id), page_number=item.chunk.page_number, chunk_ordinal=item.chunk.ordinal, similarity_score=item.similarity_score, text=item.chunk.text, embedding_model_id=item.chunk.embedding_model_id)


@router.post("/api/v1/claims/{claim_id}/assessments", response_model=AssessmentResponse, status_code=status.HTTP_201_CREATED)
def create_assessment(claim_id: str, payload: AssessmentCreateRequest, request: Request, response: Response, user: CurrentUser, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)) -> AssessmentResponse:
    if not idempotency_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Idempotency-Key is required")
    claim = _authorized_claim(claim_id, user, db)
    existing = db.scalar(select(Assessment).where(Assessment.claim_id == claim.id, Assessment.requested_by_user_id == user.id, Assessment.request_idempotency_key == idempotency_key))
    if existing:
        response.status_code = status.HTTP_200_OK
        return _response(existing)
    settings = get_settings()
    top_k = payload.topK or settings.retrieval_default_top_k
    if top_k > settings.retrieval_max_top_k:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="topK exceeds the configured limit")
    provider = LocalRulesAnalysisProvider()
    assessment = Assessment(claim_id=claim.id, requested_by_user_id=user.id, request_idempotency_key=idempotency_key, provider_id=provider.provider_id, prompt_version=provider.prompt_version, uncertainty=1.0, result_json={}, status="pending")
    db.add(assessment)
    db.flush()
    db.commit()
    try:
        retrieved = retrieve_chunks(db, str(claim.id), payload.focus, top_k)
        result = provider.analyze(payload.focus, [_analysis_evidence(item) for item in retrieved])
        assessment.status = "completed"
        assessment.uncertainty = result["uncertainty"]
        assessment.result_json = result
        for rank, item in enumerate(retrieved, start=1):
            db.add(AssessmentEvidence(assessment_id=assessment.id, document_chunk_id=item.chunk.id, rank=rank, similarity_score=item.similarity_score, citation_label=f"Document {item.document.id} / page {item.chunk.page_number} / chunk {item.chunk.ordinal}"))
        db.add(AuditEvent(actor_user_id=user.id, action="assessment.completed", entity_type="assessment", entity_id=str(assessment.id), request_id=request.headers.get("x-request-id"), metadata_json={"evidenceCount": len(retrieved), "providerId": provider.provider_id, "findingCount": len(result.get("findings", []))}))
        db.commit()
    except Exception as exc:
        db.rollback()
        failed = db.get(Assessment, assessment.id)
        if failed:
            failed.status = "failed"
            failed.failure_reason = "Assessment processing failed"
            db.add(AuditEvent(actor_user_id=user.id, action="assessment.failed", entity_type="assessment", entity_id=str(assessment.id), request_id=request.headers.get("x-request-id"), metadata_json={}))
            db.commit()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Assessment could not be completed") from exc
    db.refresh(assessment)
    return _response(assessment)


@router.get("/api/v1/assessments/{assessment_id}", response_model=AssessmentResponse)
def get_assessment(assessment_id: str, user: CurrentUser, db: Session = Depends(get_db)) -> AssessmentResponse:
    assessment = db.scalar(select(Assessment).join(Claim, Assessment.claim_id == Claim.id).where(Assessment.id == assessment_id))
    if assessment is None or (not _is_admin(user) and assessment.requested_by_user_id != user.id and db.scalar(select(Claim.owner_user_id).where(Claim.id == assessment.claim_id)) != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    return _response(assessment)
