from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.documents import EXTRACTOR_VERSION, content_hash, extract_pdf, private_storage_path, read_pdf_upload, write_extracted_text, write_private_file
from app.models import AuditEvent, Claim, Document, DocumentVersion
from app.retrieval import index_document_version
from app.schemas import DocumentResponse

router = APIRouter(tags=["documents"])


def _is_admin(user: CurrentUser) -> bool:
    return "admin" in {role.name for role in user.roles}


def _authorized_claim(claim_id: str, user: CurrentUser, db: Session) -> Claim:
    claim = db.scalar(select(Claim).where(Claim.id == claim_id))
    if claim is None or (not _is_admin(user) and claim.owner_user_id != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


def _response(document: Document, version: DocumentVersion | None) -> DocumentResponse:
    return DocumentResponse(id=document.id, claimId=document.claim_id, originalFilename=document.original_filename, contentType=document.content_type, byteSize=document.byte_size, contentHash=document.content_hash, processingStatus=document.processing_status, failureReason=document.failure_reason, pageCount=version.page_count if version else None)


@router.post("/api/v1/claims/{claim_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(claim_id: str, request: Request, response: Response, user: CurrentUser, file: UploadFile, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)) -> DocumentResponse:
    if not idempotency_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Idempotency-Key is required")
    claim = _authorized_claim(claim_id, user, db)
    existing = db.scalar(select(Document).where(Document.claim_id == claim.id, Document.idempotency_key == idempotency_key))
    if existing:
        response.status_code = status.HTTP_200_OK
        version = db.scalar(select(DocumentVersion).where(DocumentVersion.document_id == existing.id).order_by(DocumentVersion.version_number.desc()))
        return _response(existing, version)

    data, filename = await read_pdf_upload(file)
    digest = content_hash(data)
    duplicate = db.scalar(select(Document).where(Document.claim_id == claim.id, Document.content_hash == digest))
    if duplicate:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Document has already been uploaded for this claim")

    document = Document(claim_id=claim.id, original_filename=filename, content_type="application/pdf", byte_size=len(data), content_hash=digest, storage_reference=f"{digest}.pdf", idempotency_key=idempotency_key, processing_status="pending")
    db.add(document)
    db.flush()
    try:
        write_private_file(document.storage_reference, data)
        page_count, extracted_text = extract_pdf(data)
        version = DocumentVersion(document_id=document.id, version_number=1, extractor_version=EXTRACTOR_VERSION, extracted_text_reference=f"{document.id}-v1.txt", page_count=page_count)
        write_extracted_text(version.extracted_text_reference, extracted_text)
        document.processing_status = "completed"
        db.add(version)
        db.flush()
        index_document_version(db, version, extracted_text)
        db.add(AuditEvent(actor_user_id=user.id, action="document.uploaded", entity_type="document", entity_id=str(document.id), request_id=request.headers.get("x-request-id"), metadata_json={"byteSize": len(data), "pageCount": page_count, "contentHash": digest}))
        db.commit()
    except Exception as exc:
        db.rollback()
        for reference in (document.storage_reference, f"{document.id}-v1.txt"):
            try:
                private_storage_path(reference).unlink(missing_ok=True)
            except OSError:
                pass
        failed = db.get(Document, document.id)
        if failed:
            failed.processing_status = "failed"
            failed.failure_reason = "PDF extraction failed"
            db.add(AuditEvent(actor_user_id=user.id, action="document.processing_failed", entity_type="document", entity_id=str(document.id), request_id=request.headers.get("x-request-id"), metadata_json={}))
            db.commit()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="PDF could not be processed") from exc
    db.refresh(document)
    return _response(document, version)


@router.get("/api/v1/documents/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, user: CurrentUser, db: Session = Depends(get_db)) -> DocumentResponse:
    document = db.scalar(select(Document).join(Claim, Document.claim_id == Claim.id).where(Document.id == document_id))
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    claim = db.get(Claim, document.claim_id)
    if claim is None or (not _is_admin(user) and claim.owner_user_id != user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    version = db.scalar(select(DocumentVersion).where(DocumentVersion.document_id == document.id).order_by(DocumentVersion.version_number.desc()))
    return _response(document, version)
