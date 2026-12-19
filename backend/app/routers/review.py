from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.models import Assessment, AuditEvent, Claim, ReviewDecision
from app.schemas import AuditEventResponse, ReviewDecisionRequest, ReviewDecisionResponse, ReviewQueueItem

router = APIRouter(tags=["review"])


def _is_admin(user: CurrentUser) -> bool:
    return "admin" in {role.name for role in user.roles}


def _require_reviewer(user: CurrentUser) -> None:
    if not (_is_admin(user) or "claims_reviewer" in {role.name for role in user.roles}):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


def _authorized_claim(claim_id: str, user: CurrentUser, db: Session) -> Claim:
    claim = db.scalar(select(Claim).where(Claim.id == claim_id))
    if claim is None or (not _is_admin(user) and claim.owner_user_id != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


def _decision_response(decision: ReviewDecision, claim_status: str) -> ReviewDecisionResponse:
    return ReviewDecisionResponse(id=decision.id, assessmentId=decision.assessment_id, reviewerUserId=decision.reviewer_user_id, decision=decision.decision, rationale=decision.rationale, claimStatus=claim_status, createdAt=decision.created_at)


@router.get("/api/v1/reviewer/queue", response_model=list[ReviewQueueItem])
def reviewer_queue(user: CurrentUser, db: Session = Depends(get_db)) -> list[ReviewQueueItem]:
    _require_reviewer(user)
    query = select(Assessment, Claim).join(Claim, Assessment.claim_id == Claim.id).outerjoin(ReviewDecision, ReviewDecision.assessment_id == Assessment.id).where(Assessment.status == "completed", ReviewDecision.id.is_(None)).order_by(Assessment.created_at.asc())
    if not _is_admin(user):
        query = query.where(Claim.owner_user_id == user.id)
    rows = db.execute(query).all()
    return [ReviewQueueItem(assessmentId=assessment.id, claimId=claim.id, claimNumber=claim.claim_number, claimStatus=claim.status, uncertainty=assessment.uncertainty, summary=(assessment.result_json or {}).get("summary", ""), createdAt=assessment.created_at) for assessment, claim in rows]


@router.post("/api/v1/assessments/{assessment_id}/review", response_model=ReviewDecisionResponse, status_code=status.HTTP_201_CREATED)
def record_review(assessment_id: str, payload: ReviewDecisionRequest, request: Request, response: Response, user: CurrentUser, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)) -> ReviewDecisionResponse:
    _require_reviewer(user)
    if not idempotency_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Idempotency-Key is required")
    assessment = db.scalar(select(Assessment).where(Assessment.id == assessment_id))
    if assessment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    claim = _authorized_claim(str(assessment.claim_id), user, db)
    replay = db.scalar(select(ReviewDecision).where(ReviewDecision.reviewer_user_id == user.id, ReviewDecision.idempotency_key == idempotency_key))
    if replay:
        response.status_code = status.HTTP_200_OK
        return _decision_response(replay, claim.status)
    if assessment.status != "completed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment is not ready for review")
    locked_claim = db.scalar(select(Claim).where(Claim.id == claim.id).with_for_update())
    existing = db.scalar(select(ReviewDecision).where(ReviewDecision.assessment_id == assessment.id))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment has already been reviewed")
    next_status = {"approve_claim": "approved", "reject_claim": "rejected", "request_more_evidence": "needs_more_evidence"}[payload.decision]
    decision = ReviewDecision(assessment_id=assessment.id, reviewer_user_id=user.id, decision=payload.decision, rationale=payload.rationale, idempotency_key=idempotency_key)
    db.add(decision)
    locked_claim.status = next_status
    locked_claim.version += 1
    db.add(AuditEvent(actor_user_id=user.id, action="review.decision_recorded", entity_type="assessment", entity_id=str(assessment.id), request_id=request.headers.get("x-request-id"), metadata_json={"decision": payload.decision, "rationale": payload.rationale, "claimStatus": next_status}))
    db.commit()
    db.refresh(decision)
    return _decision_response(decision, locked_claim.status)


@router.get("/api/v1/claims/{claim_id}/audit", response_model=list[AuditEventResponse])
def claim_audit(claim_id: str, user: CurrentUser, db: Session = Depends(get_db)) -> list[AuditEventResponse]:
    _authorized_claim(claim_id, user, db)
    assessment_ids = [str(value) for value in db.scalars(select(Assessment.id).where(Assessment.claim_id == claim_id)).all()]
    events = db.scalars(select(AuditEvent).where(or_((AuditEvent.entity_type == "claim") & (AuditEvent.entity_id == claim_id), (AuditEvent.entity_type == "assessment") & AuditEvent.entity_id.in_(assessment_ids))).order_by(AuditEvent.created_at.desc())).all()
    return [AuditEventResponse(id=event.id, actorUserId=event.actor_user_id, action=event.action, entityType=event.entity_type, entityId=event.entity_id, requestId=event.request_id, metadata=event.metadata_json, createdAt=event.created_at) for event in events]
