from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.database import get_db
from app.dependencies import CurrentUser
from app.models import AuditEvent, SessionToken, User
from app.schemas import LoginRequest, UserResponse
from app.security import create_session_token, hash_session_token, normalize_email, verify_password

router = APIRouter(prefix="/api/v1", tags=["auth"])


def _user_response(user: User) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, roles=sorted(role.name for role in user.roles))


@router.post("/auth/login", response_model=UserResponse)
def login(payload: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)) -> UserResponse:
    user = db.scalar(select(User).options(joinedload(User.roles)).where(User.email == normalize_email(str(payload.email))))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token, token_hash = create_session_token()
    settings = get_settings()
    db.add(SessionToken(user_id=user.id, token_hash=token_hash, expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds)))
    db.add(AuditEvent(actor_user_id=user.id, action="auth.login", entity_type="user", entity_id=str(user.id), request_id=request.headers.get("x-request-id"), metadata_json={}))
    db.commit()
    response.set_cookie(settings.session_cookie_name, token, max_age=settings.session_ttl_seconds, httponly=True, secure=settings.session_cookie_secure, samesite=settings.session_cookie_samesite)
    return _user_response(user)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, request: Request, user: CurrentUser, db: Session = Depends(get_db)) -> None:
    # The session token is read explicitly from the request cookie so logout revokes exactly one session.
    settings = get_settings()
    session_cookie = request.cookies.get(settings.session_cookie_name)
    if session_cookie:
        session = db.scalar(select(SessionToken).where(SessionToken.token_hash == hash_session_token(session_cookie), SessionToken.user_id == user.id, SessionToken.revoked_at.is_(None)))
        if session:
            session.revoked_at = datetime.now(timezone.utc)
            db.add(AuditEvent(actor_user_id=user.id, action="auth.logout", entity_type="user", entity_id=str(user.id), request_id=request.headers.get("x-request-id"), metadata_json={}))
            db.commit()
    response.delete_cookie(settings.session_cookie_name)


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser) -> UserResponse:
    return _user_response(user)

