from fastapi import Request
from fastapi.responses import JSONResponse

from backend.responses.error_response import ErrorBody, ErrorDetail, ErrorResponse


def error_response(
    request: Request, status: int, code: str, message: str,
    details: list[ErrorDetail] | None = None, headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(
        code=code, message=message, details=details or [],
        request_id=request.state.request_id,
    ))
    return JSONResponse(status_code=status, content=body.model_dump(), headers=headers)
