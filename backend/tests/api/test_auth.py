from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.db.session import SessionLocal
from app.main import app
from app.models.entities import AuditLog, LoginLog, Role, User, UserSession
from app.security.passwords import hash_password


pytestmark = pytest.mark.api


@pytest.fixture()
def auth_user(integration_database_url: str):
    username = f"auth_{uuid4().hex}"
    password = f"Pass-{uuid4().hex}"
    with SessionLocal() as db:
        role = db.scalar(select(Role).where(Role.code == "ADMIN"))
        assert role is not None
        user = User(
            username=username,
            display_name="Auth Test",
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


def test_auth_login_me_logout(auth_user):
    username, password, _ = auth_user
    client = TestClient(app)

    assert client.get("/api/v1/auth/me").status_code == 401
    login_response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert login_response.status_code == 200
    assert login_response.json()["data"]["csrfToken"]
    assert client.get("/api/v1/auth/me").json()["data"]["username"] == username
    logout_response = client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": login_response.json()["data"]["csrfToken"]},
    )
    assert logout_response.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_failed_login_locks_account(auth_user):
    username, _, _ = auth_user
    client = TestClient(app)

    for _ in range(5):
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"username": username, "password": "wrong"},
            ).status_code
            == 401
        )

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username))
        assert user is not None
        assert user.failed_login_count == 5
        assert user.locked_until is not None
