from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from backend.exceptions.domain import (
    DatabaseUnavailable,
    EmailAlreadyExists,
    InvalidCredentials,
    NotAuthenticated,
)
from backend.exceptions.responses import error_response
from backend.responses.error_response import ErrorDetail

BEARER_CHALLENGE = {"WWW-Authenticate": "Bearer"}


async def http_error(request: Request, exc: HTTPException):
    code = "RESOURCE_NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
    message = "Resource not found" if exc.status_code == 404 else "Request failed"
    return error_response(request, exc.status_code, code, message, headers=exc.headers)


async def validation_error(request: Request, exc: RequestValidationError):
    if any(item["type"] == "json_invalid" for item in exc.errors()):
        return error_response(request, 400, "INVALID_JSON", "Invalid JSON body")
    # Never echo input values or validator context: they may contain credentials.
    details = [ErrorDetail(field=".".join(map(str, item["loc"])), message="Invalid value")
               for item in exc.errors()]
    return error_response(request, 422, "VALIDATION_ERROR", "Request validation failed", details)


async def database_error(request: Request, exc: DatabaseUnavailable):
    return error_response(request, 503, "SERVICE_UNAVAILABLE", "Database unavailable")


async def email_exists_error(request: Request, exc: EmailAlreadyExists):
    return error_response(request, 409, "EMAIL_EXISTS", "Email already registered")


async def invalid_credentials_error(request: Request, exc: InvalidCredentials):
    return error_response(request, 401, "INVALID_CREDENTIALS", "Invalid email or password",
                          headers=BEARER_CHALLENGE)


async def not_authenticated_error(request: Request, exc: NotAuthenticated):
    return error_response(request, 401, "UNAUTHORIZED", "Not authenticated",
                          headers=BEARER_CHALLENGE)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(DatabaseUnavailable, database_error)
    app.add_exception_handler(EmailAlreadyExists, email_exists_error)
    app.add_exception_handler(InvalidCredentials, invalid_credentials_error)
    app.add_exception_handler(NotAuthenticated, not_authenticated_error)
