from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from backend.exceptions.domain import (
    DatabaseUnavailable,
    EmailAlreadyExists,
    FieldArchived,
    InvalidCredentials,
    NotAuthenticated,
    PlantingOverlap,
    ResourceNotFound,
    RuleViolation,
)
from backend.exceptions.responses import error_response
from backend.responses.error_response import ErrorDetail

BEARER_CHALLENGE = {"WWW-Authenticate": "Bearer"}

# One 404 body for unknown URLs, missing resources and other users' resources.
NOT_FOUND_CODE = "RESOURCE_NOT_FOUND"
NOT_FOUND_MESSAGE = "Resource not found"


async def http_error(request: Request, exc: HTTPException):
    if exc.status_code == 404:
        return error_response(request, 404, NOT_FOUND_CODE, NOT_FOUND_MESSAGE, headers=exc.headers)
    return error_response(request, exc.status_code, "HTTP_ERROR", "Request failed",
                          headers=exc.headers)


async def validation_error(request: Request, exc: RequestValidationError):
    if any(item["type"] == "json_invalid" for item in exc.errors()):
        return error_response(request, 400, "INVALID_JSON", "Invalid JSON body")
    # Never echo input values or validator context: they may contain credentials.
    details = [ErrorDetail(field=".".join(map(str, item["loc"])), message="Invalid value")
               for item in exc.errors()]
    return error_response(request, 422, "VALIDATION_ERROR", "Request validation failed", details)


async def database_error(request: Request, exc: DatabaseUnavailable):
    return error_response(request, 503, "SERVICE_UNAVAILABLE", "Database unavailable")


async def resource_not_found_error(request: Request, exc: ResourceNotFound):
    return error_response(request, 404, NOT_FOUND_CODE, NOT_FOUND_MESSAGE)


async def field_archived_error(request: Request, exc: FieldArchived):
    return error_response(request, 409, "FIELD_ARCHIVED", "Field is archived")


async def planting_overlap_error(request: Request, exc: PlantingOverlap):
    return error_response(request, 409, "PLANTING_OVERLAP", "Planting seasons overlap")


async def rule_violation_error(request: Request, exc: RuleViolation):
    details = [ErrorDetail(field=f"body.{field}", message=message) for field, message in exc.errors]
    return error_response(request, 422, "VALIDATION_ERROR", "Request validation failed", details)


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
    app.add_exception_handler(FieldArchived, field_archived_error)
    app.add_exception_handler(InvalidCredentials, invalid_credentials_error)
    app.add_exception_handler(NotAuthenticated, not_authenticated_error)
    app.add_exception_handler(PlantingOverlap, planting_overlap_error)
    app.add_exception_handler(RuleViolation, rule_violation_error)
    app.add_exception_handler(ResourceNotFound, resource_not_found_error)
