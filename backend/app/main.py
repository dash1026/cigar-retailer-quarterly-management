from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
from sqlalchemy import text, update
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.core.logging import configure_logging
from app.db.session import engine
from app.db.session import SessionLocal
from app.middleware.request_context import RequestContextMiddleware
from app.middleware.csrf import CSRFMiddleware
from app.models.entities import ImportBatch

settings = get_settings()
configure_logging(settings.log_level)

app = FastAPI(title=settings.app_name, debug=settings.app_env != "production")
app.add_middleware(RequestContextMiddleware)
app.add_middleware(CSRFMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)
app.include_router(api_router)


@app.on_event("startup")
def recover_interrupted_batches() -> None:
    threshold = datetime.now(timezone.utc) - timedelta(hours=2)
    try:
        with SessionLocal() as db:
            db.execute(
                update(ImportBatch)
                .where(
                    ImportBatch.status.in_(["VALIDATING", "IMPORTING"]),
                    ImportBatch.processing_started_at.is_not(None),
                    ImportBatch.processing_started_at < threshold,
                )
                .values(
                    status="FAILED", error_summary="应用启动时检测到处理超时，需要人工复核后重试"
                )
            )
            db.commit()
    except Exception:
        # Health/readiness will expose database errors; startup should not hide the process liveness.
        pass


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return ORJSONResponse(
        {"code": exc.code, "message": exc.message, "data": {}},
        status_code=exc.status_code,
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unhandled_handler(_: Request, exc: Exception):
    if settings.app_env == "production":
        return ORJSONResponse(
            {"code": ErrorCode.INTERNAL_ERROR, "message": "系统内部错误", "data": {}},
            status_code=500,
        )
    return ORJSONResponse(
        {"code": ErrorCode.INTERNAL_ERROR, "message": str(exc), "data": {}}, status_code=500
    )


@app.get("/health")
@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    checks = {
        "database": False,
        "uploadWritable": False,
        "exportWritable": False,
        "alembicHead": False,
    }
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        checks["database"] = True
    except Exception:
        pass
    try:
        settings.upload_root.mkdir(parents=True, exist_ok=True)
        probe = Path(settings.upload_root) / ".health"
        probe.write_text("ok")
        probe.unlink()
        checks["uploadWritable"] = True
    except Exception:
        pass
    try:
        settings.export_root.mkdir(parents=True, exist_ok=True)
        probe = Path(settings.export_root) / ".health"
        probe.write_text("ok")
        probe.unlink()
        checks["exportWritable"] = True
    except Exception:
        pass
    try:
        with engine.connect() as conn:
            current = conn.execute(text("select version_num from alembic_version")).scalar()
        cfg = Config("alembic.ini")
        script = ScriptDirectory.from_config(cfg)
        checks["alembicHead"] = current in script.get_heads()
    except Exception:
        pass
    return ORJSONResponse(
        {"status": "ok" if all(checks.values()) else "degraded", "checks": checks},
        status_code=200 if all(checks.values()) else 503,
    )
