"""Backward-compatible lazy schema exports; prefer domain schema imports."""
from importlib import import_module

from backend.schemas.base import EntitySchema, PartialUpdateSchema

_DOMAINS = {'UserCreate': 'auth', 'UserUpdate': 'auth', 'UserRead': 'auth', 'CropCreate': 'plantings', 'CropRead': 'plantings', 'FieldCreate': 'fields', 'FieldUpdate': 'fields', 'FieldRead': 'fields', 'SoilCreate': 'fields', 'SoilRead': 'fields', 'PlantingCreate': 'plantings', 'PlantingUpdate': 'plantings', 'PlantingRead': 'plantings', 'WeatherDailyCreate': 'weather', 'WeatherDailyRead': 'weather', 'RecommendationRequest': 'recommendations', 'RecommendationCreate': 'recommendations', 'RecommendationRecord': 'recommendations', 'IrrigationLogCreate': 'journal', 'IrrigationLogUpdate': 'journal', 'IrrigationLogRead': 'journal'}

__all__ = ['EntitySchema', 'PartialUpdateSchema', 'UserCreate', 'UserUpdate', 'UserRead', 'CropCreate', 'CropRead', 'FieldCreate', 'FieldUpdate', 'FieldRead', 'SoilCreate', 'SoilRead', 'PlantingCreate', 'PlantingUpdate', 'PlantingRead', 'WeatherDailyCreate', 'WeatherDailyRead', 'RecommendationRequest', 'RecommendationCreate', 'RecommendationRecord', 'IrrigationLogCreate', 'IrrigationLogUpdate', 'IrrigationLogRead']


_DOMAINS["LoginRequest"] = "auth"
__all__.append("LoginRequest")


def __getattr__(name: str):
    if name not in _DOMAINS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f"backend.modules.{_DOMAINS[name]}.schemas"), name)
    globals()[name] = value
    return value
