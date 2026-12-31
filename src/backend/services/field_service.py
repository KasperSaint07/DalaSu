"""Fields and their soil versions for the authenticated owner."""
from dataclasses import asdict, dataclass
from datetime import date
from typing import Protocol

from backend.repositories.field_repository import FieldRecord, SoilRecord
from backend.schemas.entities import FieldCreate, SoilCreate
from backend.schemas.pagination import PageRequest, split_page
from backend.services.clock import Clock, local_date
from backend.services.ownership import require_found

FIELDS_RESOURCE = "fields"
SOIL_RESOURCE = "soil"


@dataclass(frozen=True)
class FieldView(FieldRecord):
    current_local_date: date


class FieldStore(Protocol):
    def create(self, owner_id: int, data: FieldCreate) -> FieldRecord: ...

    def get(self, owner_id: int, field_id: int) -> FieldRecord | None: ...

    def list_after(self, owner_id: int, archived: bool, after_id: int,
                   limit: int) -> list[FieldRecord]: ...

    def create_soil(self, owner_id: int, field_id: int, data: SoilCreate) -> SoilRecord | None: ...

    def list_soil_after(self, owner_id: int, field_id: int, after_id: int,
                        limit: int) -> list[SoilRecord] | None: ...


class FieldService:
    def __init__(self, fields: FieldStore, clock: Clock):
        self.fields = fields
        self.clock = clock

    def _view(self, field: FieldRecord) -> FieldView:
        return FieldView(**asdict(field),
                         current_local_date=local_date(self.clock(), field.timezone))

    def create_field(self, owner_id: int, data: FieldCreate) -> FieldView:
        return self._view(self.fields.create(owner_id, data))

    def get_field(self, owner_id: int, field_id: int) -> FieldView:
        return self._view(require_found(self.fields.get(owner_id, field_id)))

    def list_fields(self, owner_id: int, archived: bool,
                    page: PageRequest) -> tuple[list[FieldView], str | None]:
        rows = self.fields.list_after(owner_id, archived, page.after_id, page.limit + 1)
        items, next_cursor = split_page(FIELDS_RESOURCE, rows, page)
        return [self._view(item) for item in items], next_cursor

    def create_soil(self, owner_id: int, field_id: int, data: SoilCreate) -> SoilRecord:
        return require_found(self.fields.create_soil(owner_id, field_id, data))

    def list_soil(self, owner_id: int, field_id: int,
                  page: PageRequest) -> tuple[list[SoilRecord], str | None]:
        rows = require_found(self.fields.list_soil_after(owner_id, field_id, page.after_id,
                                                         page.limit + 1))
        return split_page(SOIL_RESOURCE, rows, page)
