from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.models import AuditEvent, Claim
from app.schemas import ClaimCreateRequest, ClaimResponse

router = APIRouter(prefix="/api/v1/claims", tags=["claims"])


def _response(claim: Claim) -> ClaimResponse:
    return ClaimResponse(id=claim.id, claimNumber=claim.claim_number, ownerUserId=claim.owner_user_id, status=claim.status, version=claim.version)


def _is_admin(user: CurrentUser) -> bool:
    return "admin" in {role.name for role in user.roles}


@router.post("", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
def create_claim(payload: ClaimCreateRequest, response: Response, request: Request, user: CurrentUser, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)) -> ClaimResponse:
    if not idempotency_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Idempotency-Key is required")
    existing = db.scalar(select(Claim).where(Claim.owner_user_id == user.id, Claim.idempotency_key == idempotency_key))
    if existing:
        response.status_code = status.HTTP_200_OK
        return _response(existing)
    claim = Claim(claim_number=payload.claimNumber, owner_user_id=user.id, idempotency_key=idempotency_key)
    db.add(claim)
    db.flush()
    db.add(AuditEvent(actor_user_id=user.id, action="claim.created", entity_type="claim", entity_id=str(claim.id), request_id=request.headers.get("x-request-id"), metadata_json={}))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if "claim_number" in str(exc.orig).lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Claim number already exists") from exc
        raise
    db.refresh(claim)
    return _response(claim)


@router.get("", response_model=list[ClaimResponse])
def list_claims(user: CurrentUser, db: Session = Depends(get_db)) -> list[ClaimResponse]:
    query = select(Claim).order_by(Claim.created_at.desc())
    if not _is_admin(user):
        query = query.where(Claim.owner_user_id == user.id)
    return [_response(claim) for claim in db.scalars(query).all()]


@router.get("/{claim_id}", response_model=ClaimResponse)
def get_claim(claim_id: str, user: CurrentUser, db: Session = Depends(get_db)) -> ClaimResponse:
    claim = db.scalar(select(Claim).where(Claim.id == claim_id))
    if claim is None or (not _is_admin(user) and claim.owner_user_id != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return _response(claim)

