from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import Settings
from backend.middleware.failed_request_logging import FailedRequestLoggingMiddleware


def register_middleware(app: FastAPI, settings: Settings) -> None:
    app.add_middleware(FailedRequestLoggingMiddleware)
    # CORS runs outermost so generated error responses retain its headers.
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type", "Accept-Language", "Idempotency-Key"],
        expose_headers=["X-Request-ID"],
    )
