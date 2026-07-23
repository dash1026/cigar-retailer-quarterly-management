from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.errors import AppError, ErrorCode
from app.core.response import ok, page
from app.db.session import get_db
from app.models.entities import ImportBatch, ImportStagingRow, ReportingPeriod, User
from app.services.audit_service import write_audit
from app.services.file_access import can_download_source, source_file_response
from app.services.import_service import (
    confirm_batch,
    create_and_activate_batch,
    create_batch,
    publish_batch,
)

router = APIRouter(prefix="/import-batches", tags=["import-batches"])


def out(b: ImportBatch) -> dict:
    period = b.period
    return {
        "id": b.id,
        "batchNumber": b.batch_number,
        "periodId": b.period_id,
        "periodCode": period.period_code if period else None,
        "status": b.status,
        "isCurrent": b.is_current,
        "isPublished": b.is_published,
        "customerFileOriginalName": b.customer_file_original_name,
        "scoringFileOriginalName": b.scoring_file_original_name,
        "totalRows": b.total_rows,
        "successRows": b.success_rows,
        "warningRows": b.warning_rows,
        "failedRows": b.failed_rows,
        "uploadedAt": b.uploaded_at.isoformat() if b.uploaded_at else None,
        "remark": b.remark,
    }


@router.post("")
def upload_batch(
    request: Request,
    year: int = Form(...),
    quarter: int = Form(...),
    customerFile: UploadFile = File(...),
    scoringFile: UploadFile = File(...),
    remark: str | None = Form(None),
    autoActivate: bool = Form(True),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("batch:upload")),
):
    if autoActivate:
        batch = create_and_activate_batch(
            db, year, quarter, customerFile, scoringFile, remark, user.id
        )
        action = "UPLOAD_AND_ACTIVATE_BATCH"
    else:
        batch = create_batch(db, year, quarter, customerFile, scoringFile, remark, user.id)
        action = "UPLOAD_BATCH"
    write_audit(
        db,
        request,
        user.id,
        action,
        "SUCCESS",
        "IMPORT_BATCH",
        batch.id,
        {"batchNumber": batch.batch_number},
    )
    db.commit()
    return ok(out(batch))


@router.get("")
def list_batches(
    page_num: int = 1,
    pageSize: int = 20,
    db: Session = Depends(get_db),
    _=Depends(require_permission("record:read")),
):
    stmt = (
        select(ImportBatch)
        .join(ReportingPeriod)
        .order_by(
            ReportingPeriod.year.desc(),
            ReportingPeriod.quarter.desc(),
            ImportBatch.uploaded_at.desc(),
        )
    )
    total = db.scalar(select(func.count()).select_from(ImportBatch)) or 0
    items = db.scalars(stmt.offset((page_num - 1) * pageSize).limit(pageSize)).all()
    return ok(page([out(x) for x in items], page_num, pageSize, total))


@router.get("/{batch_id}")
def get_batch(
    batch_id: str, db: Session = Depends(get_db), _=Depends(require_permission("record:read"))
):
    b = db.get(ImportBatch, batch_id)
    if not b:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    return ok(out(b))


@router.get("/{batch_id}/preview")
def preview(
    batch_id: str, db: Session = Depends(get_db), _=Depends(require_permission("record:read"))
):
    b = db.get(ImportBatch, batch_id)
    if not b:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    rows = db.scalars(
        select(ImportStagingRow)
        .where(
            ImportStagingRow.batch_id == batch_id, ImportStagingRow.source_type == "CIGAR_SCORING"
        )
        .order_by(ImportStagingRow.source_row_number)
        .limit(50)
    ).all()
    errors = db.scalars(
        select(ImportStagingRow)
        .where(
            ImportStagingRow.batch_id == batch_id, ImportStagingRow.validation_status != "SUCCESS"
        )
        .order_by(ImportStagingRow.source_row_number)
    ).all()
    return ok(
        {
            "batch": out(b),
            "previewRows": [r.normalized_data for r in rows],
            "errors": [
                {
                    "row": r.source_row_number,
                    "status": r.validation_status,
                    "message": r.validation_message,
                    "data": r.normalized_data,
                }
                for r in errors
            ],
        }
    )


@router.get("/{batch_id}/errors")
def errors(
    batch_id: str, db: Session = Depends(get_db), _=Depends(require_permission("record:read"))
):
    rows = db.scalars(
        select(ImportStagingRow)
        .where(
            ImportStagingRow.batch_id == batch_id, ImportStagingRow.validation_status != "SUCCESS"
        )
        .order_by(ImportStagingRow.source_row_number)
    ).all()
    return ok(
        [
            {
                "row": r.source_row_number,
                "status": r.validation_status,
                "message": r.validation_message,
                "data": r.normalized_data,
            }
            for r in rows
        ]
    )


@router.post("/{batch_id}/confirm")
def confirm(
    batch_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("batch:confirm")),
):
    b = db.get(ImportBatch, batch_id)
    if not b:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    batch = confirm_batch(db, b, user.id)
    write_audit(
        db,
        request,
        user.id,
        "CONFIRM_IMPORT",
        "SUCCESS",
        "IMPORT_BATCH",
        batch.id,
        {"batchNumber": batch.batch_number},
    )
    db.commit()
    return ok(out(batch))


@router.post("/{batch_id}/publish")
def publish(
    batch_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("batch:publish")),
):
    b = db.get(ImportBatch, batch_id)
    if not b:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    batch = publish_batch(db, b, user.id)
    write_audit(
        db,
        request,
        user.id,
        "PUBLISH_BATCH",
        "SUCCESS",
        "IMPORT_BATCH",
        batch.id,
        {"batchNumber": batch.batch_number},
    )
    db.commit()
    return ok(out(batch))


@router.post("/{batch_id}/cancel")
def cancel(
    batch_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("batch:confirm")),
):
    b = db.get(ImportBatch, batch_id)
    if not b:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    b.status = "CANCELLED"
    write_audit(db, request, user.id, "CANCEL_IMPORT", "SUCCESS", "IMPORT_BATCH", b.id)
    db.commit()
    return ok(out(b))


@router.post("/{batch_id}/archive")
def archive(
    batch_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("batch:archive")),
):
    b = db.get(ImportBatch, batch_id)
    if not b:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    b.status = "ARCHIVED"
    write_audit(db, request, user.id, "ARCHIVE_BATCH", "SUCCESS", "IMPORT_BATCH", b.id)
    db.commit()
    return ok(out(b))


@router.get("/{batch_id}/source-files/{file_type}")
def download_source_file(
    batch_id: str,
    file_type: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("record:read")),
):
    batch = db.get(ImportBatch, batch_id)
    if not batch:
        raise AppError(ErrorCode.BATCH_NOT_FOUND, "批次不存在", 404)
    if not can_download_source(batch, user):
        raise AppError(ErrorCode.FORBIDDEN, "权限不足", 403)
    response = source_file_response(batch, file_type)
    write_audit(
        db,
        request,
        user.id,
        "DOWNLOAD_SOURCE_FILE",
        "SUCCESS",
        "IMPORT_BATCH",
        batch.id,
        {"fileType": file_type},
    )
    db.commit()
    return response
