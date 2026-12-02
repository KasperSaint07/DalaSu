"""ASGI entry point: uvicorn backend.main:app."""
from backend.application import create_app

app = create_app()
