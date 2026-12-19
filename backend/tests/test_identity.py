from uuid import uuid4
from io import BytesIO

from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import delete, select

from app.database import SessionLocal
from app.main import app
from app.models import AuditEvent, Claim, Document, DocumentVersion, Role, SessionToken, User
from app.retrieval import LocalHashEmbeddingProvider, chunk_pages, index_document_version
from app.security import hash_password


client = TestClient(app)


def create_user(email: str, role_name: str) -> User:
    with SessionLocal.begin() as db:
        user = User(email=email, password_hash=hash_password("correct horse battery"))
        user.roles.append(db.scalar(select(Role).where(Role.name == role_name)))
        db.add(user)
        db.flush()
        db.refresh(user)
        return user


def delete_user(user_id) -> None:
    with SessionLocal.begin() as db:
        claim_ids = list(db.scalars(select(Claim.id).where(Claim.owner_user_id == user_id)))
        if claim_ids:
            db.execute(delete(AuditEvent).where(AuditEvent.entity_id.in_([str(item) for item in claim_ids])))
            db.execute(delete(Claim).where(Claim.id.in_(claim_ids)))
        db.execute(delete(SessionToken).where(SessionToken.user_id == user_id))
        db.execute(delete(AuditEvent).where(AuditEvent.actor_user_id == user_id))
        db.execute(delete(User).where(User.id == user_id))


def pdf_bytes() -> bytes:
    output = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(output)
    return output.getvalue()


def test_login_me_and_logout() -> None:
    email = f"reviewer-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    try:
        login = client.post("/api/v1/auth/login", json={"email": email, "password": "correct horse battery"})
        assert login.status_code == 200
        assert login.json()["roles"] == ["claims_reviewer"]
        assert client.get("/api/v1/me").status_code == 200
        assert client.post("/api/v1/auth/logout").status_code == 204
        assert client.get("/api/v1/me").status_code == 401
    finally:
        delete_user(user.id)


def test_claim_isolation_and_idempotency() -> None:
    first_email = f"first-{uuid4()}@example.com"
    second_email = f"second-{uuid4()}@example.com"
    first = create_user(first_email, "claims_reviewer")
    second = create_user(second_email, "claims_reviewer")
    try:
        first_client = TestClient(app)
        second_client = TestClient(app)
        first_login = first_client.post("/api/v1/auth/login", json={"email": first_email, "password": "correct horse battery"})
        assert first_login.status_code == 200
        created = first_client.post("/api/v1/claims", headers={"Idempotency-Key": "same-request"}, json={"claimNumber": f"CL-{uuid4()}"})
        assert created.status_code == 201
        repeated = first_client.post("/api/v1/claims", headers={"Idempotency-Key": "same-request"}, json={"claimNumber": "ignored-on-replay"})
        assert repeated.status_code == 200
        assert repeated.json()["id"] == created.json()["id"]
        second_login = second_client.post("/api/v1/auth/login", json={"email": second_email, "password": "correct horse battery"})
        assert second_login.status_code == 200
        assert second_client.get("/api/v1/claims").json() == []
    finally:
        delete_user(first.id)
        delete_user(second.id)


def test_login_failures_do_not_enumerate_users() -> None:
    email = f"known-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    try:
        wrong_password = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong password value"})
        unknown_email = client.post("/api/v1/auth/login", json={"email": "unknown@example.com", "password": "wrong password value"})
        assert wrong_password.status_code == 401
        assert unknown_email.status_code == 401
        assert wrong_password.json() == unknown_email.json()
    finally:
        delete_user(user.id)


def test_pdf_upload_extracts_and_is_idempotent(tmp_path) -> None:
    from app.config import get_settings

    get_settings().document_storage_dir = str(tmp_path)
    email = f"documents-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    try:
        reviewer = TestClient(app)
        assert reviewer.post("/api/v1/auth/login", json={"email": email, "password": "correct horse battery"}).status_code == 200
        claim = reviewer.post("/api/v1/claims", headers={"Idempotency-Key": f"claim-{uuid4()}"}, json={"claimNumber": f"CL-{uuid4()}"})
        document = reviewer.post(f"/api/v1/claims/{claim.json()['id']}/documents", headers={"Idempotency-Key": "document-request"}, files={"file": ("../../unsafe.pdf", pdf_bytes(), "application/pdf")})
        assert document.status_code == 201
        assert document.json()["processingStatus"] == "completed"
        assert document.json()["pageCount"] == 1
        replay = reviewer.post(f"/api/v1/claims/{claim.json()['id']}/documents", headers={"Idempotency-Key": "document-request"}, files={"file": ("ignored.pdf", pdf_bytes(), "application/pdf")})
        assert replay.status_code == 200
        assert replay.json()["id"] == document.json()["id"]
        fetched = reviewer.get(f"/api/v1/documents/{document.json()['id']}")
        assert fetched.status_code == 200
        assert (tmp_path / f"{document.json()['contentHash']}.pdf").exists()
    finally:
        delete_user(user.id)


def test_pdf_upload_rejects_invalid_signature(tmp_path) -> None:
    from app.config import get_settings

    get_settings().document_storage_dir = str(tmp_path)
    email = f"invalid-document-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    try:
        reviewer = TestClient(app)
        reviewer.post("/api/v1/auth/login", json={"email": email, "password": "correct horse battery"})
        claim = reviewer.post("/api/v1/claims", headers={"Idempotency-Key": f"claim-{uuid4()}"}, json={"claimNumber": f"CL-{uuid4()}"})
        response = reviewer.post(f"/api/v1/claims/{claim.json()['id']}/documents", headers={"Idempotency-Key": "invalid-document"}, files={"file": ("bad.pdf", b"not a pdf", "application/pdf")})
        assert response.status_code == 400
    finally:
        delete_user(user.id)


def test_retrieval_is_claim_scoped_and_returns_citations() -> None:
    email = f"retrieval-{uuid4()}@example.com"
    other_email = f"other-retrieval-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    other = create_user(other_email, "claims_reviewer")
    try:
        reviewer = TestClient(app)
        outsider = TestClient(app)
        assert reviewer.post("/api/v1/auth/login", json={"email": email, "password": "correct horse battery"}).status_code == 200
        assert outsider.post("/api/v1/auth/login", json={"email": other_email, "password": "correct horse battery"}).status_code == 200
        claim = reviewer.post("/api/v1/claims", headers={"Idempotency-Key": f"claim-{uuid4()}"}, json={"claimNumber": f"CL-{uuid4()}"})
        extracted = "[Page 1]\nwater damage policy deductible coverage\n\n[Page 2]\nvehicle repair estimate collision evidence"
        with SessionLocal.begin() as db:
            document = Document(claim_id=claim.json()["id"], original_filename="evidence.pdf", content_type="application/pdf", byte_size=100, content_hash=uuid4().hex + uuid4().hex, storage_reference=f"{uuid4()}.pdf", idempotency_key=f"document-{uuid4()}", processing_status="completed")
            db.add(document)
            db.flush()
            version = DocumentVersion(document_id=document.id, version_number=1, extractor_version="test", extracted_text_reference=f"{document.id}-v1.txt", page_count=2)
            db.add(version)
            db.flush()
            count = index_document_version(db, version, extracted, LocalHashEmbeddingProvider(384, "test-hash"))
            assert count == 2
        response = reviewer.post(f"/api/v1/claims/{claim.json()['id']}/retrieval", json={"query": "water damage", "topK": 2})
        assert response.status_code == 200
        assert response.json()["results"][0]["pageNumber"] == 1
        assert response.json()["results"][0]["embeddingModelId"] == "test-hash"
        assert outsider.post(f"/api/v1/claims/{claim.json()['id']}/retrieval", json={"query": "water damage"}).status_code == 404
    finally:
        delete_user(user.id)
        delete_user(other.id)


def test_assessment_is_evidence_backed_idempotent_and_advisory() -> None:
    email = f"assessment-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    try:
        reviewer = TestClient(app)
        assert reviewer.post("/api/v1/auth/login", json={"email": email, "password": "correct horse battery"}).status_code == 200
        claim = reviewer.post("/api/v1/claims", headers={"Idempotency-Key": f"claim-{uuid4()}"}, json={"claimNumber": f"CL-{uuid4()}"})
        extracted = "[Page 1]\nThe report contains fraud concerns and the amount total is 1000.\n\n[Page 2]\nThe amount total is 1250 and the policy says not covered."
        with SessionLocal.begin() as db:
            document = Document(claim_id=claim.json()["id"], original_filename="assessment.pdf", content_type="application/pdf", byte_size=100, content_hash=uuid4().hex + uuid4().hex, storage_reference=f"{uuid4()}.pdf", idempotency_key=f"document-{uuid4()}", processing_status="completed")
            db.add(document)
            db.flush()
            version = DocumentVersion(document_id=document.id, version_number=1, extractor_version="test", extracted_text_reference=f"{document.id}-v1.txt", page_count=2)
            db.add(version)
            db.flush()
            assert index_document_version(db, version, extracted, LocalHashEmbeddingProvider(384, "test-hash")) == 2
        assessment = reviewer.post(f"/api/v1/claims/{claim.json()['id']}/assessments", headers={"Idempotency-Key": "assessment-request"}, json={"focus": "Review evidence", "topK": 2})
        assert assessment.status_code == 201
        body = assessment.json()
        assert body["status"] == "completed"
        assert body["insufficientEvidence"] is False
        assert any(item["category"] == "risk" for item in body["findings"])
        assert all(item["citations"] for item in body["findings"])
        assert "approve" not in str(body).lower()
        replay = reviewer.post(f"/api/v1/claims/{claim.json()['id']}/assessments", headers={"Idempotency-Key": "assessment-request"}, json={"focus": "ignored"})
        assert replay.status_code == 200
        assert replay.json()["id"] == body["id"]
        fetched = reviewer.get(f"/api/v1/assessments/{body['id']}")
        assert fetched.status_code == 200
    finally:
        delete_user(user.id)


def test_human_review_transitions_claim_and_is_audited() -> None:
    email = f"review-{uuid4()}@example.com"
    user = create_user(email, "claims_reviewer")
    try:
        reviewer = TestClient(app)
        assert reviewer.post("/api/v1/auth/login", json={"email": email, "password": "correct horse battery"}).status_code == 200
        claim = reviewer.post("/api/v1/claims", headers={"Idempotency-Key": f"claim-{uuid4()}"}, json={"claimNumber": f"CL-{uuid4()}"})
        claim_id = claim.json()["id"]
        extracted = "[Page 1]\nThe report contains fraud concerns and the amount total is 1000."
        with SessionLocal.begin() as db:
            document = Document(claim_id=claim_id, original_filename="review.pdf", content_type="application/pdf", byte_size=100, content_hash=uuid4().hex + uuid4().hex, storage_reference=f"{uuid4()}.pdf", idempotency_key=f"document-{uuid4()}", processing_status="completed")
            db.add(document)
            db.flush()
            version = DocumentVersion(document_id=document.id, version_number=1, extractor_version="test", extracted_text_reference=f"{document.id}-v1.txt", page_count=1)
            db.add(version)
            db.flush()
            index_document_version(db, version, extracted, LocalHashEmbeddingProvider(384, "test-hash"))
        assessment = reviewer.post(f"/api/v1/claims/{claim_id}/assessments", headers={"Idempotency-Key": "review-assessment"}, json={"focus": "Review evidence"})
        assert assessment.status_code == 201
        queue = reviewer.get("/api/v1/reviewer/queue")
        assert queue.status_code == 200
        assert any(item["assessmentId"] == assessment.json()["id"] for item in queue.json())
        decision = reviewer.post(f"/api/v1/assessments/{assessment.json()['id']}/review", headers={"Idempotency-Key": "human-decision"}, json={"decision": "approve_claim", "rationale": "Human review verified the available evidence and claim record."})
        assert decision.status_code == 201
        assert decision.json()["claimStatus"] == "approved"
        claim_after = reviewer.get(f"/api/v1/claims/{claim_id}")
        assert claim_after.json()["status"] == "approved"
        assert claim_after.json()["version"] == 2
        replay = reviewer.post(f"/api/v1/assessments/{assessment.json()['id']}/review", headers={"Idempotency-Key": "human-decision"}, json={"decision": "reject_claim", "rationale": "Ignored on replay"})
        assert replay.status_code == 200
        conflict = reviewer.post(f"/api/v1/assessments/{assessment.json()['id']}/review", headers={"Idempotency-Key": "different-decision"}, json={"decision": "reject_claim", "rationale": "This must not overwrite the original decision."})
        assert conflict.status_code == 409
        assert reviewer.get("/api/v1/reviewer/queue").json() == []
        audit = reviewer.get(f"/api/v1/claims/{claim_id}/audit")
        assert audit.status_code == 200
        assert any(item["action"] == "review.decision_recorded" for item in audit.json())
    finally:
        delete_user(user.id)

