from datetime import timedelta
from http.cookies import SimpleCookie
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.main import app
from app.models.entities import AuditLog, LoginLog, Role, User, UserSession
from app.security.passwords import hash_password
from app.security.sessions import hash_token


pytestmark = pytest.mark.integration


def _cookie_value(set_cookie: str, name: str) -> str:
    cookie = SimpleCookie()
    cookie.load(set_cookie)
    return cookie[name].value


@pytest.fixture()
def session_user(integration_database_url: str):
    username = f"session_{uuid4().hex}"
    password = f"Pass-{uuid4().hex}"
    with SessionLocal() as db:
        role = db.scalar(select(Role).where(Role.code == "ADMIN"))
        assert role is not None
        user = User(
            username=username,
            display_name="Session Test",
            password_hash=hash_password(password),
            must_change_password=False,
        )
        user.roles.append(role)
        db.add(user)
        db.commit()
        db.refresh(user)
        user_id = user.id
    try:
        yield username, password, user_id
    finally:
        with SessionLocal() as db:
            db.execute(delete(UserSession).where(UserSession.user_id == user_id))
            db.execute(delete(AuditLog).where(AuditLog.user_id == user_id))
            db.execute(delete(LoginLog).where(LoginLog.user_id == user_id))
            db.execute(delete(User).where(User.id == user_id))
            db.commit()


def test_login_cookie_hash_me_logout_and_expiry(session_user):
    username, password, user_id = session_user
    settings = get_settings()
    client = TestClient(app)

    login_response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert login_response.status_code == 200
    csrf_token = login_response.json()["data"]["csrfToken"]
    raw_token = _cookie_value(login_response.headers["set-cookie"], settings.session_cookie_name)

    with SessionLocal() as db:
        sessions = db.scalars(select(UserSession).where(UserSession.user_id == user_id)).all()
        assert len(sessions) == 1
        session = sessions[0]
        assert session.token_hash == hash_token(raw_token)
        assert session.token_hash != raw_token
        assert session.csrf_token_hash == hash_token(csrf_token)
        assert session.csrf_token_hash != csrf_token

    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["data"]["username"] == username

    logout_response = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert logout_response.status_code == 200
    assert settings.session_cookie_name in logout_response.headers["set-cookie"]
    assert "Max-Age=0" in logout_response.headers["set-cookie"]

    with SessionLocal() as db:
        revoked_at = db.scalar(select(UserSession.revoked_at).where(UserSession.user_id == user_id))
        assert revoked_at is not None

    assert client.get("/api/v1/auth/me").status_code == 401

    expired_login = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert expired_login.status_code == 200
    with SessionLocal() as db:
        session = db.scalar(
            select(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .order_by(UserSession.created_at.desc())
        )
        assert session is not None
        session.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert client.get("/api/v1/auth/me").status_code == 401


def test_disabled_user_and_password_change_invalidate_existing_session(session_user):
    username, password, user_id = session_user

    disabled_client = TestClient(app)
    disabled_login = disabled_client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert disabled_login.status_code == 200
    with SessionLocal() as db:
        user = db.get(User, user_id)
        assert user is not None
        user.is_active = False
        db.commit()
    assert disabled_client.get("/api/v1/auth/me").status_code == 401

    changed_client = TestClient(app)
    with SessionLocal() as db:
        user = db.get(User, user_id)
        assert user is not None
        user.is_active = True
        db.commit()
    changed_login = changed_client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert changed_login.status_code == 200
    with SessionLocal() as db:
        user = db.get(User, user_id)
        assert user is not None
        user.password_changed_at = utcnow()
        db.commit()
    assert changed_client.get("/api/v1/auth/me").status_code == 401


def test_csrf_token_is_bound_to_session(session_user):
    username, password, _ = session_user
    first = TestClient(app)
    second = TestClient(app)

    first_login = first.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    second_login = second.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert first_login.status_code == 200
    assert second_login.status_code == 200

    first_csrf = first_login.json()["data"]["csrfToken"]
    second_csrf = second_login.json()["data"]["csrfToken"]
    assert (
        first.post("/api/v1/auth/logout", headers={"X-CSRF-Token": second_csrf}).status_code == 403
    )
    assert (
        first.post("/api/v1/auth/logout", headers={"X-CSRF-Token": first_csrf}).status_code == 200
    )
