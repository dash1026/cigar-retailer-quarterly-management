from fastapi import APIRouter

from app.api.v1 import (
    audit,
    auth,
    comparisons,
    dashboard,
    import_batches,
    periods,
    records,
    retailers,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(periods.router)
api_router.include_router(import_batches.router)
api_router.include_router(records.router)
api_router.include_router(comparisons.router)
api_router.include_router(retailers.router)
api_router.include_router(users.router)
api_router.include_router(audit.router)
