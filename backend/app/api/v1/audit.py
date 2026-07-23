from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.response import ok
from app.db.session import get_db
from app.models.entities import AuditLog, LoginLog

router = APIRouter(tags=["audit"])


@router.get("/audit-logs")
def audit_logs(db: Session = Depends(get_db), _=Depends(require_permission("audit:read"))):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(200)).all()
    return ok(
        [
            {
                "id": r.id,
                "action": r.action,
                "userId": r.user_id,
                "result": r.result,
                "resourceType": r.resource_type,
                "resourceId": r.resource_id,
                "createdAt": r.created_at.isoformat(),
            }
            for r in rows
        ]
    )


@router.get("/login-logs")
def login_logs(db: Session = Depends(get_db), _=Depends(require_permission("audit:read"))):
    rows = db.scalars(select(LoginLog).order_by(LoginLog.created_at.desc()).limit(200)).all()
    return ok(
        [
            {
                "id": r.id,
                "username": r.username,
                "userId": r.user_id,
                "success": r.success,
                "failureReason": r.failure_reason,
                "createdAt": r.created_at.isoformat(),
            }
            for r in rows
        ]
    )
