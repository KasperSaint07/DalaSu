"""Load all domain models for migrations and complete foreign-key metadata."""
from backend.database.base import Base
from backend.modules.auth.models import User
from backend.modules.plantings.models import Crop
from backend.modules.fields.models import Field
from backend.modules.fields.models import Soil
from backend.modules.plantings.models import Planting
from backend.modules.weather.models import WeatherDaily
from backend.modules.recommendations.models import Recommendation
from backend.modules.journal.models import IrrigationLog

__all__ = ['Base', 'User', 'Crop', 'Field', 'Soil', 'Planting', 'WeatherDaily', 'Recommendation', 'IrrigationLog']
