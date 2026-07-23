from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.errors import AppError, ErrorCode
from app.core.response import ok
from app.db.session import get_db
from app.models.entities import LoginLog, User
from app.security.passwords import hash_password, verify_password
from app.security.sessions import create_session, destroy_session, rotate_csrf_token
from app.services.audit_service import write_audit

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str


def user_out(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "displayName": user.display_name,
        "roles": [r.code for r in user.roles],
        "permissions": sorted({p.code for r in user.roles for p in r.permissions}),
        "mustChangePassword": user.must_change_password,
    }


@router.post("/login")
def login(payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    failure = None
    if not user or not verify_password(payload.password, user.password_hash):
        failure = "用户名或密码错误"
    elif not user.is_active:
        failure = "账号已禁用"
    elif user.locked_until and user.locked_until > datetime.now(timezone.utc):
        failure = "账号被锁定"
    if failure:
        if user:
            user.failed_login_count += 1
            if user.failed_login_count >= 5:
                user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
        db.add(
            LoginLog(
                username=payload.username,
                user_id=user.id if user else None,
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
                success=False,
                failure_reason=failure,
            )
        )
        write_audit(
            db,
            request,
            user.id if user else None,
            "LOGIN",
            "FAILED",
            "USER",
            user.id if user else None,
            {"username": payload.username, "reason": failure},
        )
        db.commit()
        code = (
            ErrorCode.ACCOUNT_DISABLED
            if failure == "账号已禁用"
            else ErrorCode.ACCOUNT_LOCKED
            if failure == "账号被锁定"
            else ErrorCode.BAD_CREDENTIALS
        )
        raise AppError(code, failure, 401)
    if user is None:
        raise AppError(ErrorCode.BAD_CREDENTIALS, "用户名或密码错误", 401)
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)
    db.add(
        LoginLog(
            username=payload.username,
            user_id=user.id,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            success=True,
        )
    )
    write_audit(
        db, request, user.id, "LOGIN", "SUCCESS", "USER", user.id, {"username": payload.username}
    )
    db.commit()
    result = user_out(user)
    response_obj = ok(result)
    _, csrf_token = create_session(db, response_obj, user.id, request)
    db.commit()
    result["csrfToken"] = csrf_token
    response_obj.body = response_obj.render({"code": 0, "message": "success", "data": result})
    response_obj.headers["content-length"] = str(len(response_obj.body))
    return response_obj


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    write_audit(db, request, user.id, "LOGOUT", "SUCCESS", "USER", user.id)
    db.commit()
    response_obj = ok()
    destroy_session(request, response_obj, db)
    db.commit()
    return response_obj


@router.get("/me")
def me(user: User = Depends(current_user)):
    return ok(user_out(user))


@router.get("/csrf")
def csrf(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    token = rotate_csrf_token(request, db)
    db.commit()
    if not token:
        raise AppError(ErrorCode.SESSION_EXPIRED, "Session 已过期", 401)
    return ok({"csrfToken": token, "userId": user.id})


@router.post("/change-password")
def change_password(
    payload: ChangePasswordIn,
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, user.password_hash):
        raise AppError(ErrorCode.BAD_CREDENTIALS, "旧密码错误", 400)
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    user.password_changed_at = datetime.now(timezone.utc)
    write_audit(db, request, user.id, "CHANGE_PASSWORD", "SUCCESS", "USER", user.id)
    db.commit()
    return ok()
