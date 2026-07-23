from pathlib import Path
from urllib.parse import quote

from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.domain.importer.file_security import sanitize_filename
from app.models.entities import ImportBatch, User


def ensure_upload_path(path_text: str) -> Path:
    settings = get_settings()
    root = settings.upload_root.resolve()
    path = Path(path_text).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise AppError(ErrorCode.NOT_FOUND, "资源不存在", 404) from exc
    if not path.is_file():
        raise AppError(ErrorCode.NOT_FOUND, "资源不存在", 404)
    return path


def can_download_source(batch: ImportBatch, user: User) -> bool:
    role_codes = {role.code for role in user.roles}
    if "ADMIN" in role_codes or "AUDITOR" in role_codes:
        return True
    return batch.uploaded_by == user.id


def source_file_response(batch: ImportBatch, file_type: str) -> FileResponse:
    if file_type == "customer":
        original = batch.customer_file_original_name
        path = ensure_upload_path(batch.customer_file_storage_path)
    elif file_type == "scoring":
        original = batch.scoring_file_original_name
        path = ensure_upload_path(batch.scoring_file_storage_path)
    else:
        raise AppError(ErrorCode.PARAM_ERROR, "文件类型只能为 customer 或 scoring")
    safe_name = sanitize_filename(original)
    quoted = quote(safe_name)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=safe_name,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"},
    )
