import os
import sys

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.entities import Role, User
from app.security.passwords import hash_password


def main() -> int:
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_INITIAL_PASSWORD")
    if not password or password in {"replace-before-first-start", "admin", "password"}:
        print("ADMIN_INITIAL_PASSWORD must be set to a strong non-default value", file=sys.stderr)
        return 2
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == username)):
            print(f"admin user already exists: {username}")
            return 0
        role = db.scalar(select(Role).where(Role.code == "ADMIN"))
        if not role:
            print("ADMIN role missing; run alembic upgrade head first", file=sys.stderr)
            return 3
        user = User(
            username=username,
            display_name="系统管理员",
            password_hash=hash_password(password),
            must_change_password=True,
        )
        user.roles.append(role)
        db.add(user)
        db.commit()
        print(f"created admin user: {username}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
