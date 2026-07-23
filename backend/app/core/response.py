from typing import Any

from fastapi.responses import ORJSONResponse


def ok(data: Any = None, message: str = "success") -> ORJSONResponse:
    return ORJSONResponse({"code": 0, "message": message, "data": data if data is not None else {}})


def page(items: list[Any], page_num: int, page_size: int, total: int) -> dict[str, Any]:
    return {
        "items": items,
        "page": page_num,
        "pageSize": page_size,
        "total": total,
        "totalPages": (total + page_size - 1) // page_size if page_size else 0,
    }
