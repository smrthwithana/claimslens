import os

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Role, User
from app.security import hash_password, normalize_email


def main() -> None:
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL")
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
    if not email or not password:
        raise SystemExit("BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD are required")
    if len(password) < 12:
        raise SystemExit("BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters")
    with SessionLocal.begin() as db:
        user = db.scalar(select(User).where(User.email == normalize_email(email)))
        if user is None:
            user = User(email=normalize_email(email), password_hash=hash_password(password))
            db.add(user)
            db.flush()
        admin = db.scalar(select(Role).where(Role.name == "admin"))
        if admin is None:
            raise SystemExit("admin role is not seeded; run migrations first")
        if admin not in user.roles:
            user.roles.append(admin)
    print(f"Bootstrap admin ensured: {normalize_email(email)}")


if __name__ == "__main__":
    main()

