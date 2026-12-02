from pydantic import BaseModel

from backend.models.health import HealthStatus


class HealthResponse(BaseModel):
    status: HealthStatus
