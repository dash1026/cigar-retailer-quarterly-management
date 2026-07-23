from enum import IntEnum


class ErrorCode(IntEnum):
    SUCCESS = 0
    PARAM_ERROR = 40001
    EXCEL_FORMAT_ERROR = 40002
    EXCEL_STRUCTURE_ERROR = 40003
    MISSING_REQUIRED_FIELD = 40004
    FILE_TOO_LARGE = 40005
    FILE_READ_ERROR = 40006
    FILE_TYPE_ORDER_ERROR = 40007
    NO_VALID_BUSINESS_DATA = 40008
    FORMULA_CACHE_MISSING = 40009
    PERIOD_DATE_MISMATCH = 40010
    UNAUTHENTICATED = 40101
    SESSION_EXPIRED = 40102
    BAD_CREDENTIALS = 40103
    ACCOUNT_LOCKED = 40104
    ACCOUNT_DISABLED = 40105
    FORBIDDEN = 40301
    CSRF_FAILED = 40302
    NOT_FOUND = 40401
    BATCH_NOT_FOUND = 40402
    RETAILER_NOT_FOUND = 40403
    PERIOD_NOT_FOUND = 40404
    DUPLICATE_SUBMIT = 40901
    DUPLICATE_LICENSE = 40902
    PERIOD_CLOSED = 40903
    BATCH_CANNOT_PUBLISH = 40904
    PERIOD_CURRENT_EXISTS = 40905
    VALIDATION_FAILED = 42201
    PURCHASE_QUANTITY_ERROR = 42202
    SCORE_ERROR = 42203
    RATE_LIMITED = 42901
    INTERNAL_ERROR = 50001
    DB_ERROR = 50002
    FILE_STORAGE_ERROR = 50004


class AppError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int = 400,
        headers: dict[str, str] | None = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.headers = headers or {}
        super().__init__(message)
