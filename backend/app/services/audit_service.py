from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.entities import AuditLog


def write_audit(
    db: Session,
    request: Request | None,
    user_id: str | None,
    action: str,
    result: str = "SUCCESS",
    resource_type: str | None = None,
    resource_id: str | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            request_id=getattr(getattr(request, "state", None), "request_id", None),
            ip_address=request.client.host if request and request.client else None,
            user_agent=request.headers.get("user-agent") if request else None,
            result=result,
            detail=detail or {},
        )
    )
