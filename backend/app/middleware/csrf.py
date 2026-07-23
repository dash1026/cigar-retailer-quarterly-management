from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.errors import ErrorCode
from app.db.session import SessionLocal
from app.security.sessions import verify_csrf_token

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
EXEMPT_PATHS = {"/api/v1/auth/login", "/health", "/health/live", "/health/ready"}


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method in SAFE_METHODS or request.url.path in EXEMPT_PATHS:
            return await call_next(request)
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        supplied = request.headers.get("X-CSRF-Token")
        with SessionLocal() as db:
            ok = verify_csrf_token(request, db, supplied)
            if ok:
                db.commit()
        if not ok:
            return JSONResponse(
                {"code": ErrorCode.CSRF_FAILED, "message": "CSRF 校验失败", "data": {}},
                status_code=403,
            )
        return await call_next(request)
