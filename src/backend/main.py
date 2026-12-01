"""Run with: uvicorn backend.main:create_app --factory."""
from contextlib import asynccontextmanager
import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg import Error
from psycopg_pool import ConnectionPool, PoolTimeout
from starlette.exceptions import HTTPException

from backend.config import Settings

logger = logging.getLogger(__name__)


def error_response(request, status, code, message, details=None, headers=None):
    return JSONResponse(status_code=status, content={"error": {
        "code": code, "message": message, "details": details or [],
        "request_id": request.state.request_id,
    }}, headers=headers)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        # Lazy connections allow liveness even when PostgreSQL is unavailable.
        with ConnectionPool(
            settings.database_url.get_secret_value(), min_size=0, max_size=5,
            timeout=settings.database_timeout_seconds,
            kwargs={"connect_timeout": settings.database_timeout_seconds,
                    "options": "-c statement_timeout=3000"},
            check=ConnectionPool.check_connection,
        ) as pool:
            app.state.db = pool
            yield

    app = FastAPI(title="DalaSu API", version="0.1.0", lifespan=lifespan)

    @app.middleware("http")
    async def request_id(request, call_next):
        request.state.request_id = str(uuid4())
        try:
            response = await call_next(request)
        except Exception:
            logger.error("Unhandled request failure request_id=%s", request.state.request_id)
            response = error_response(request, 500, "INTERNAL_ERROR", "Internal server error")
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    # Last registered middleware runs outermost, including for generated 500s.
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["GET", "POST", "PATCH"],
                       allow_headers=["Authorization", "Content-Type", "Accept-Language",
                                      "Idempotency-Key"],
                       expose_headers=["X-Request-ID"])

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        code = "RESOURCE_NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        return error_response(request, exc.status_code, code,
                              "Resource not found" if exc.status_code == 404 else "Request failed",
                              headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        if any(item["type"] == "json_invalid" for item in exc.errors()):
            return error_response(request, 400, "INVALID_JSON", "Invalid JSON body")
        # Do not echo inputs or validator context (may contain passwords).
        details = [{"field": ".".join(map(str, item["loc"])),
                    "message": "Invalid value"} for item in exc.errors()]
        return error_response(request, 422, "VALIDATION_ERROR", "Request validation failed", details)

    @app.get("/health/live", tags=["health"])
    def live():
        return {"status": "ok"}

    @app.get("/health/ready", tags=["health"], responses={503: {"description": "Database unavailable"}})
    def ready(request: Request):
        try:
            with request.app.state.db.connection() as conn:
                # Check schema presence as well as connectivity.
                conn.execute("SELECT 1 FROM users LIMIT 0")
        except (Error, PoolTimeout):
            return error_response(request, 503, "SERVICE_UNAVAILABLE", "Database unavailable")
        return {"status": "ok"}

    return app
