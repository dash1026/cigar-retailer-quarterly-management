from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_permission
from app.core.errors import AppError, ErrorCode
from app.core.response import ok
from app.db.session import get_db
from app.models.entities import Role, User
from app.security.passwords import hash_password
from app.services.audit_service import write_audit

router = APIRouter(prefix="/users", tags=["users"])


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=10)
    roles: list[str] = ["OPERATOR"]


class UserPatch(BaseModel):
    display_name: str | None = None
    is_active: bool | None = None


def out(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "displayName": u.display_name,
        "isActive": u.is_active,
        "mustChangePassword": u.must_change_password,
        "roles": [r.code for r in u.roles],
    }


@router.get("")
def list_users(db: Session = Depends(get_db), _=Depends(require_permission("user:manage"))):
    return ok(
        [
            out(u)
            for u in db.scalars(
                select(User).options(selectinload(User.roles)).order_by(User.username)
            ).all()
        ]
    )


@router.post("")
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("user:manage")),
):
    roles = db.scalars(select(Role).where(Role.code.in_(payload.roles))).all()
    u = User(
        username=payload.username,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        must_change_password=True,
    )
    u.roles = list(roles)
    db.add(u)
    db.flush()
    write_audit(
        db,
        request,
        actor.id,
        "CREATE_USER",
        "SUCCESS",
        "USER",
        u.id,
        {"username": u.username, "roles": payload.roles},
    )
    db.commit()
    db.refresh(u)
    return ok(out(u))


@router.get("/{user_id}")
def get_user(
    user_id: str, db: Session = Depends(get_db), _=Depends(require_permission("user:manage"))
):
    user = db.scalar(select(User).options(selectinload(User.roles)).where(User.id == user_id))
    if not user:
        raise AppError(ErrorCode.NOT_FOUND, "用户不存在", 404)
    return ok(out(user))


@router.patch("/{user_id}")
def patch_user(
    user_id: str,
    payload: UserPatch,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("user:manage")),
):
    u = db.get(User, user_id)
    if not u:
        raise AppError(ErrorCode.NOT_FOUND, "用户不存在", 404)
    if payload.display_name is not None:
        u.display_name = payload.display_name
    if payload.is_active is not None:
        u.is_active = payload.is_active
    action = "DISABLE_USER" if payload.is_active is False else "UPDATE_USER"
    write_audit(
        db,
        request,
        actor.id,
        action,
        "SUCCESS",
        "USER",
        u.id,
        {"displayNameChanged": payload.display_name is not None, "isActive": payload.is_active},
    )
    db.commit()
    db.refresh(u)
    return ok(out(u))


@router.post("/{user_id}/reset-password")
def reset_password(
    user_id: str,
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("user:manage")),
):
    u = db.get(User, user_id)
    if not u:
        raise AppError(ErrorCode.NOT_FOUND, "用户不存在", 404)
    u.password_hash = hash_password(payload["password"])
    u.must_change_password = True
    write_audit(db, request, actor.id, "RESET_PASSWORD", "SUCCESS", "USER", u.id)
    db.commit()
    return ok()


@router.post("/{user_id}/roles")
def set_roles(
    user_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    _=Depends(require_permission("user:manage")),
):
    u = db.get(User, user_id)
    if not u:
        raise AppError(ErrorCode.NOT_FOUND, "用户不存在", 404)
    u.roles = list(db.scalars(select(Role).where(Role.code.in_(payload.get("roles", [])))).all())
    db.commit()
    return ok(out(u))
