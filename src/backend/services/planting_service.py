"""Planting seasons and the rules a new season must satisfy."""
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import date
from typing import Protocol

from backend.exceptions.domain import RuleViolation
from backend.repositories.planting_repository import (
    PlantingContext,
    PlantingRecord,
    PlantingStatus,
)
from backend.schemas.entities import PlantingCreate
from backend.schemas.pagination import PageRequest, split_page
from backend.services.clock import Clock, local_date
from backend.services.ownership import require_found

PLANTINGS_RESOURCE = "plantings"


@dataclass(frozen=True)
class PlantingView(PlantingRecord):
    current_local_date: date


class PlantingStore(Protocol):
    def create(self, owner_id: int, field_id: int, data: PlantingCreate,
               check: Callable[[PlantingContext], None]) -> PlantingRecord: ...

    def get(self, owner_id: int, field_id: int, planting_id: int) -> PlantingRecord | None: ...

    def list_after(self, owner_id: int, field_id: int, status: PlantingStatus, after_id: int,
                   limit: int) -> list[PlantingRecord] | None: ...


def check_planting(data: PlantingCreate, context: PlantingContext, today: date) -> None:
    """Raise RuleViolation naming every body field that breaks a season rule."""
    errors = []
    if data.planted_on > today:
        errors.append(("planted_on", "Must not be after the field's current date"))
    if data.balance_start_date < data.planted_on:
        errors.append(("balance_start_date", "Must not be before planted_on"))
    elif data.balance_start_date > today:
        errors.append(("balance_start_date", "Must not be after the field's current date"))
    if context.root_depth_m > context.soil_depth_m:
        errors.append(("soil_id", "Soil depth must not be less than the crop root depth"))
    # Total available water, FAO-56 Eq. 82 (docs/19-fao56-calculation-rules.md); all Decimal.
    taw_mm = 1000 * (context.field_capacity - context.wilting_point) * context.root_depth_m
    if data.initial_depletion_mm > taw_mm:
        errors.append(("initial_depletion_mm", "Must not exceed the total available water"))
    if errors:
        raise RuleViolation(errors)


class PlantingService:
    def __init__(self, plantings: PlantingStore, clock: Clock):
        self.plantings = plantings
        self.clock = clock

    def _view(self, planting: PlantingRecord) -> PlantingView:
        return PlantingView(**asdict(planting),
                            current_local_date=local_date(self.clock(), planting.timezone))

    def create_planting(self, owner_id: int, field_id: int, data: PlantingCreate) -> PlantingView:
        return self._view(self.plantings.create(
            owner_id, field_id, data,
            lambda context: check_planting(data, context,
                                           local_date(self.clock(), context.timezone))))

    def get_planting(self, owner_id: int, field_id: int, planting_id: int) -> PlantingView:
        return self._view(require_found(self.plantings.get(owner_id, field_id, planting_id)))

    def list_plantings(self, owner_id: int, field_id: int, status: PlantingStatus,
                       page: PageRequest) -> tuple[list[PlantingView], str | None]:
        rows = require_found(self.plantings.list_after(owner_id, field_id, status,
                                                       page.after_id, page.limit + 1))
        items, next_cursor = split_page(PLANTINGS_RESOURCE, rows, page)
        return [self._view(item) for item in items], next_cursor
