from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.database import get_db
from app.models import SessionToken, User
from app.security import hash_session_token


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    session_cookie = request.cookies.get(get_settings().session_cookie_name)
    if not session_cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    session = db.scalar(
        select(SessionToken)
        .options(joinedload(SessionToken.user).joinedload(User.roles))
        .where(SessionToken.token_hash == hash_session_token(session_cookie))
    )
    now = datetime.now(timezone.utc)
    if session is None or session.revoked_at is not None or session.expires_at <= now or not session.user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return session.user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(role_name: str):
    def dependency(user: CurrentUser) -> User:
        if role_name not in {role.name for role in user.roles}:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user

    return dependency

