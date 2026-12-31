from datetime import date

from backend.schemas.entities import PlantingRead


class PlantingResponse(PlantingRead):
    current_local_date: date
