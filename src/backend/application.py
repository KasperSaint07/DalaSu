"""Application composition; implementation lives in dedicated layers."""
from fastapi import FastAPI

from backend.config import Settings
from backend.lifespan import lifespan
from backend.exceptions.handlers import register_exception_handlers
from backend.middleware.registration import register_middleware
from backend.routes.routes import router


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="DalaSu API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings or Settings()
    register_exception_handlers(app)
    register_middleware(app, app.state.settings)
    app.include_router(router)
    return app
