import hmac
import secrets
from datetime import timedelta
from hashlib import sha256
from typing import Any

from fastapi import Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import utcnow
from app.models.entities import UserSession


def hash_token(token: str) -> str:
    settings = get_settings()
    return hmac.new(
        settings.app_secret_key.encode("utf-8"), token.encode("utf-8"), sha256
    ).hexdigest()


def _client_ip(request: Request | None) -> str | None:
    if not request:
        return None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else None


def create_session(
    db: Session, response: Response, user_id: str, request: Request | None = None
) -> tuple[str, str]:
    settings = get_settings()
    raw_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    now = utcnow()
    db.add(
        UserSession(
            user_id=user_id,
            token_hash=hash_token(raw_token),
            csrf_token_hash=hash_token(csrf_token),
            expires_at=now + timedelta(seconds=settings.session_max_age_seconds),
            last_accessed_at=now,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent") if request else None,
        )
    )
    response.set_cookie(
        settings.session_cookie_name,
        raw_token,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.session_secure,
        samesite="lax",
    )
    return raw_token, csrf_token


def get_session_record(request: Request, db: Session) -> UserSession | None:
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        return None
    session = db.scalar(select(UserSession).where(UserSession.token_hash == hash_token(raw_token)))
    now = utcnow()
    if not session or session.revoked_at is not None or session.expires_at <= now:
        return None
    if session.last_accessed_at is None or now - session.last_accessed_at >= timedelta(minutes=5):
        session.last_accessed_at = now
        session.expires_at = now + timedelta(seconds=settings.session_max_age_seconds)
        db.flush()
    return session


def get_session(request: Request, db: Session) -> dict[str, Any] | None:
    session = get_session_record(request, db)
    if not session:
        return None
    db.commit()
    return {
        "user_id": session.user_id,
        "csrf_token_hash": session.csrf_token_hash,
        "session_id": session.id,
        "created_at": session.created_at,
    }


def rotate_csrf_token(request: Request, db: Session) -> str | None:
    session = get_session_record(request, db)
    if not session:
        return None
    token = secrets.token_urlsafe(32)
    session.csrf_token_hash = hash_token(token)
    db.flush()
    return token


def verify_csrf_token(request: Request, db: Session, supplied: str | None) -> bool:
    if not supplied:
        return False
    session = get_session_record(request, db)
    if not session:
        return False
    return hmac.compare_digest(session.csrf_token_hash, hash_token(supplied))


def destroy_session(request: Request, response: Response, db: Session) -> None:
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token:
        session = db.scalar(
            select(UserSession).where(UserSession.token_hash == hash_token(raw_token))
        )
        if session and session.revoked_at is None:
            session.revoked_at = utcnow()
            db.flush()
    response.delete_cookie(settings.session_cookie_name)


def delete_expired_sessions(db: Session, revoked_before=None) -> int:
    now = utcnow()
    revoked_predicate = UserSession.revoked_at.is_not(None)
    if revoked_before is not None:
        revoked_predicate = revoked_predicate & (UserSession.revoked_at < revoked_before)
    result = db.execute(
        delete(UserSession).where((UserSession.expires_at < now) | revoked_predicate)
    )
    db.commit()
    return result.rowcount or 0
