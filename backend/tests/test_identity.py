from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.database import SessionLocal
from app.main import app
from app.models import AuditEvent, Claim, Role, SessionToken, User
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

