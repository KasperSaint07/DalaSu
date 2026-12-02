"""Log failed HTTP requests and correlate responses with server diagnostics."""
import logging
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from backend.exceptions.responses import error_response

logger = logging.getLogger(__name__)


class FailedRequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.request_id = str(uuid4())
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled request failure method=%s path=%s status=500 request_id=%s",
                             request.method, request.url.path, request.state.request_id)
            response = error_response(request, 500, "INTERNAL_ERROR", "Internal server error")
        else:
            if response.status_code >= 400:
                level = logging.ERROR if response.status_code >= 500 else logging.WARNING
                logger.log(level, "Failed request method=%s path=%s status=%s request_id=%s",
                           request.method, request.url.path, response.status_code,
                           request.state.request_id)
        response.headers["X-Request-ID"] = request.state.request_id
        return response
