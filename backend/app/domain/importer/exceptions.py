from app.core.errors import AppError, ErrorCode


class ExcelImportError(AppError):
    pass


class ExcelFormatError(ExcelImportError):
    def __init__(self, message: str):
        super().__init__(ErrorCode.EXCEL_FORMAT_ERROR, message)


class ExcelStructureError(ExcelImportError):
    def __init__(self, message: str):
        super().__init__(ErrorCode.EXCEL_STRUCTURE_ERROR, message)


class FormulaCacheMissingError(ExcelImportError):
    def __init__(self, message: str):
        super().__init__(ErrorCode.FORMULA_CACHE_MISSING, message)
