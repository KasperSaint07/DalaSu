"""Compatibility exports; new code imports from domain packages."""
from backend.modules.auth.schemas import (
    LoginRequest,
    normalize_email,
    NormalizedEmail,
    Password,
    UserCreate,
    UserUpdate,
    UserRead,
)
from backend.modules.plantings.schemas import (
    CropCoefficient,
    CropCreate,
    CropRead,
    PlantingCreate,
    PlantingUpdate,
    PlantingRead,
)
from backend.modules.fields.schemas import (
    FieldCreate,
    FieldUpdate,
    FieldRead,
    SoilCreate,
    SoilRead,
)
from backend.modules.weather.schemas import (
    Temperature,
    WeatherDailyCreate,
    WeatherDailyRead,
)
from backend.modules.recommendations.schemas import (
    RecommendationRequest,
    RecommendationCreate,
    RecommendationRecord,
)
from backend.modules.journal.schemas import (
    IrrigationLogCreate,
    IrrigationLogUpdate,
    IrrigationLogRead,
)

__all__ = ['normalize_email', 'NormalizedEmail', 'Password', 'UserCreate', 'LoginRequest', 'UserUpdate', 'UserRead', 'CropCoefficient', 'CropCreate', 'CropRead', 'FieldCreate', 'FieldUpdate', 'FieldRead', 'SoilCreate', 'SoilRead', 'PlantingCreate', 'PlantingUpdate', 'PlantingRead', 'Temperature', 'WeatherDailyCreate', 'WeatherDailyRead', 'RecommendationRequest', 'RecommendationCreate', 'RecommendationRecord', 'IrrigationLogCreate', 'IrrigationLogUpdate', 'IrrigationLogRead']
