from pathlib import Path
from zipfile import BadZipFile, ZipFile
import hashlib
import re

from app.domain.importer.exceptions import ExcelFormatError

XLSX_MIME_MAGIC = b"PK"
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._\\-\\u4e00-\\u9fff]+")


def sanitize_filename(name: str) -> str:
    cleaned = SAFE_NAME_RE.sub("_", Path(name).name).strip("._")
    return cleaned or "upload.xlsx"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_xlsx(path: Path, max_size_bytes: int) -> None:
    if path.suffix.lower() != ".xlsx":
        raise ExcelFormatError("仅允许上传 .xlsx 文件，不允许 .xls 或 .xlsm")
    if path.stat().st_size > max_size_bytes:
        raise ExcelFormatError("文件超过大小限制")
    with path.open("rb") as f:
        if f.read(2) != XLSX_MIME_MAGIC:
            raise ExcelFormatError("文件不是有效的 Office Open XML 压缩包")
    try:
        with ZipFile(path) as zf:
            total_uncompressed = 0
            for info in zf.infolist():
                total_uncompressed += info.file_size
                if (
                    info.file_size > 0
                    and info.compress_size > 0
                    and info.file_size / info.compress_size > 200
                ):
                    raise ExcelFormatError("疑似 ZIP Bomb 文件")
            if total_uncompressed > max_size_bytes * 80:
                raise ExcelFormatError("压缩包展开后过大")
            if "[Content_Types].xml" not in zf.namelist():
                raise ExcelFormatError("文件缺少 xlsx 内容类型定义")
    except BadZipFile as exc:
        raise ExcelFormatError("文件 ZIP 结构无效") from exc
