"""Compatibility exports; new code imports from domain packages."""
from backend.database.model_registry import Base
from backend.modules.auth.models import (
    User,
)
from backend.modules.plantings.models import (
    Crop,
    Planting,
)
from backend.modules.fields.models import (
    Field,
    Soil,
)
from backend.modules.weather.models import (
    WeatherDaily,
)
from backend.modules.recommendations.models import (
    Recommendation,
)
from backend.modules.journal.models import (
    IrrigationLog,
)

__all__ = ['Base', 'User', 'Crop', 'Field', 'Soil', 'Planting', 'WeatherDaily', 'Recommendation', 'IrrigationLog']
