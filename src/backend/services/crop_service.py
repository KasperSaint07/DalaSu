"""Crop catalog listing; crops are shared reference data, not owned by users."""
from typing import Protocol

from backend.repositories.crop_repository import CropRecord
from backend.schemas.pagination import PageRequest, encode_cursor

CROPS_RESOURCE = "crops"


class CropStore(Protocol):
    def list_after(self, after_id: int, limit: int) -> list[CropRecord]: ...


class CropService:
    def __init__(self, crops: CropStore):
        self.crops = crops

    def list_crops(self, page: PageRequest) -> tuple[list[CropRecord], str | None]:
        # One extra row tells whether another page exists without a COUNT query.
        rows = self.crops.list_after(page.after_id, page.limit + 1)
        items = rows[:page.limit]
        has_more = len(rows) > page.limit
        return items, encode_cursor(CROPS_RESOURCE, items[-1].id) if has_more else None
