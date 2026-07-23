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
def csrf_user(integration_database_url: str):
    username = f"csrf_{uuid4().hex}"
    password = f"Pass-{uuid4().hex}"
    with SessionLocal() as db:
        role = db.scalar(select(Role).where(Role.code == "ADMIN"))
        assert role is not None
        user = User(
            username=username,
            display_name="CSRF Test",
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


def test_write_request_requires_session_bound_csrf(csrf_user):
    username, password, _ = csrf_user
    client = TestClient(app)

    login_response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert login_response.status_code == 200
    csrf_token = login_response.json()["data"]["csrfToken"]

    assert client.post("/api/v1/auth/logout").status_code == 403
    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "bad"}).status_code == 403
    assert (
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token}).status_code == 200
    )


def test_csrf_endpoint_rotates_token(csrf_user):
    username, password, _ = csrf_user
    client = TestClient(app)

    login_response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert login_response.status_code == 200
    original = login_response.json()["data"]["csrfToken"]
    rotated_response = client.get("/api/v1/auth/csrf")
    assert rotated_response.status_code == 200
    rotated = rotated_response.json()["data"]["csrfToken"]
    assert rotated != original
    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": original}).status_code == 403
    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": rotated}).status_code == 200
