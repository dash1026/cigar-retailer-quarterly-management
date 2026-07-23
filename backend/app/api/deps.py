from collections.abc import Callable
from datetime import datetime

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError, ErrorCode
from app.db.session import get_db
from app.models.entities import Role, User
from app.security.sessions import get_session


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    session = get_session(request, db)
    if not session or not session.get("user_id"):
        raise AppError(ErrorCode.UNAUTHENTICATED, "未登录", 401)
    user = db.scalar(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == session["user_id"])
    )
    if not user:
        raise AppError(ErrorCode.SESSION_EXPIRED, "Session 已过期", 401)
    if not user.is_active:
        raise AppError(ErrorCode.ACCOUNT_DISABLED, "账号已禁用", 401)
    session_created_at = session.get("created_at")
    if (
        user.password_changed_at
        and isinstance(session_created_at, datetime)
        and session_created_at <= user.password_changed_at
    ):
        raise AppError(ErrorCode.SESSION_EXPIRED, "Session 已过期", 401)
    return user


def require_permission(code: str) -> Callable:
    def _dep(user: User = Depends(current_user)) -> User:
        permissions = {p.code for role in user.roles for p in role.permissions}
        if code not in permissions:
            raise AppError(ErrorCode.FORBIDDEN, "权限不足", 403)
        return user

    return _dep
