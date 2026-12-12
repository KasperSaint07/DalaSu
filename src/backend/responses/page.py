from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Collection envelope: ``{"items": [...], "next_cursor": null | "<opaque>"}``."""
    items: list[T]
    next_cursor: str | None
