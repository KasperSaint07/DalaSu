from datetime import date

from backend.schemas.entities import FieldRead


class FieldResponse(FieldRead):
    current_local_date: date
