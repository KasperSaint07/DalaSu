"""Boundary validation and serialization independent of database availability."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json

import pytest
from pydantic import TypeAdapter, ValidationError

from backend.modules.auth.models import User
from backend.schemas.base import CalendarDate, DatabaseId, UtcTimestamp
from backend.modules.plantings.schemas import CropCreate
from backend.modules.fields.schemas import FieldCreate, FieldRead, FieldUpdate
from backend.modules.journal.schemas import IrrigationLogCreate, IrrigationLogUpdate
from backend.modules.plantings.schemas import PlantingCreate, PlantingRead, PlantingUpdate
from backend.modules.recommendations.schemas import RecommendationCreate, RecommendationRequest
from backend.modules.fields.schemas import SoilCreate
from backend.modules.auth.schemas import UserCreate, UserRead, UserUpdate
from backend.modules.weather.schemas import WeatherDailyCreate

FIELD = dict(name=" Field ", area_ha=12, latitude=43.25, longitude=76.95)
SOIL = dict(texture="loam", field_capacity=0.3, wilting_point=0.15, depth_m=1.2, source="manual")
PLANTING = dict(crop_id="2", soil_id="20", planted_on="2026-04-15", initial_depletion_mm=20)
CROP = dict(code="maize:v1", name_ru="Кукуруза", name_kk="Жүгері", kc_initial=0.3,
            kc_mid=1.2, kc_end=0.35, initial_days=20, development_days=30, mid_days=40,
            late_days=30, root_depth_m=1, depletion_fraction=0.5, source="fixture", version="v1")
WEATHER = dict(field_id="10", weather_date="2026-06-01", kind="forecast", source="fixture",
               issued_at="2026-06-01T00:00:00Z", tmin_c=15, tmax_c=28, humidity_pct=45,
               wind_2m_ms=2, solar_radiation_mj_m2=22, precipitation_mm=0)
RECOMMENDATION = dict(planting_id="30", field_id="10", weather_id="40", target_date="2026-06-01",
                      model_version="v1", method="fao56", irrigation_mm=0, depletion_mm=80,
                      effective_precipitation_mm=0, etc_mm=6, explanation="Test", input_snapshot={})
IRRIGATION = dict(occurred_at="2025-06-01T09:00:00+05:00", applied_mm=22.5)


@pytest.mark.parametrize("schema,data", [
    (FieldCreate, FIELD), (CropCreate, CROP), (SoilCreate, SOIL),
    (PlantingCreate, PLANTING), (WeatherDailyCreate, WEATHER),
    (RecommendationCreate, RECOMMENDATION), (IrrigationLogCreate, IRRIGATION),
])
def test_entity_create_schemas_accept_valid_data_and_reject_unknown_fields(schema, data):
    value = schema.model_validate(data)
    assert value.model_dump()
    with pytest.raises(ValidationError):
        schema.model_validate({**data, "unknown_property": "unexpected"})
    # Generating JSON Schema must not require an active database connection.
    assert schema.model_json_schema()["type"] == "object"


@pytest.mark.parametrize("schema,data,changes", [
    (FieldCreate, FIELD, {"name": "   "}),
    (FieldCreate, FIELD, {"area_ha": 0}),
    (FieldCreate, FIELD, {"latitude": 90.000001}),
    (FieldCreate, FIELD, {"longitude": -180.000001}),
    (FieldCreate, FIELD, {"timezone": "Not/A_Timezone"}),
    (FieldCreate, FIELD, {"timezone": "../UTC"}),
    (FieldCreate, FIELD, {"area_ha": 100000000}),
    (FieldCreate, FIELD, {"area_ha": Decimal("0.00001")}),
    (FieldCreate, FIELD, {"area_ha": "12"}),
    (FieldCreate, FIELD, {"area_ha": True}),
    (FieldCreate, FIELD, {"area_ha": float("nan")}),
    (FieldCreate, FIELD, {"elevation_m": float("inf")}),
    (FieldCreate, FIELD, {"user_id": "1"}),
    (CropCreate, CROP, {"kc_mid": 3.001}),
    (CropCreate, CROP, {"initial_days": True}),
    (CropCreate, CROP, {"initial_days": 2147483648}),
    (CropCreate, CROP, {"depletion_fraction": 1}),
    (SoilCreate, SOIL, {"wilting_point": 0.3}),
    (SoilCreate, SOIL, {"wilting_point": 0.31}),
    (SoilCreate, SOIL, {"field_capacity": 1.0001}),
    (SoilCreate, SOIL, {"depth_m": 0}),
    (PlantingCreate, PLANTING, {"initial_depletion_mm": -1}),
    (PlantingCreate, PLANTING, {"irrigation_efficiency": 0}),
    (WeatherDailyCreate, WEATHER, {"tmin_c": 29}),
    (WeatherDailyCreate, WEATHER, {"humidity_pct": 101}),
    (WeatherDailyCreate, WEATHER, {"precipitation_mm": 3001}),
    (WeatherDailyCreate, WEATHER, {"kind": "estimated"}),
    (RecommendationCreate, RECOMMENDATION, {"irrigation_mm": -1}),
    (RecommendationCreate, RECOMMENDATION, {"input_snapshot": []}),
    (RecommendationCreate, RECOMMENDATION, {"input_snapshot": {"value": float("nan")}}),
    (RecommendationCreate, RECOMMENDATION, {"method": "hybrid", "fallback_reason": "ndvi_stale"}),
    (IrrigationLogCreate, IRRIGATION, {"applied_mm": 0}),
    (IrrigationLogCreate, IRRIGATION, {"efficiency": None}),
    (IrrigationLogCreate, IRRIGATION, {"efficiency": 1.001}),
])
def test_invalid_entity_data_is_rejected(schema, data, changes):
    with pytest.raises(ValidationError):
        schema.model_validate({**data, **changes})


def test_user_normalization_and_password_secrecy():
    password = "  long password  "
    user = UserCreate(email=" FARMER@EXAMPLE.COM ", password=password, display_name=" Алия ")
    assert user.email == "farmer@example.com"
    assert user.display_name == "Алия"
    assert user.language_code == "ru"
    assert user.password.get_secret_value() == password
    assert "password" not in user.model_dump()
    assert password not in repr(user)
    for changes in ({"password": "short"}, {"password": "a" * 129}, {"email": "invalid"},
                    {"language_code": "en"}, {"password_hash": "not-allowed"},
                    {"display_name": "x" * 101}, {"display_name": "   "}):
        with pytest.raises(ValidationError):
            UserCreate.model_validate(dict(email="farmer@example.com", password=password,
                                           display_name="Алия") | changes)


def test_user_orm_projection_excludes_hash_and_serializes_bigint_as_string():
    user = User(id=9223372036854775807, email="farmer@example.com", password_hash="private-hash",
                display_name="Test", language_code="ru", created_at=datetime.now(timezone.utc))
    result = UserRead.model_validate(user).model_dump(mode="json")
    assert result["id"] == "9223372036854775807"
    assert "password_hash" not in result
    assert "private-hash" not in json.dumps(result)


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "0", "-1", "01", "1.0", " 1", "1e3", 2**63, "9" * 5000])
def test_invalid_identifiers(value):
    with pytest.raises(ValidationError):
        TypeAdapter(DatabaseId).validate_python(value)


@pytest.mark.parametrize("value", ["2026-02-30", "2026-6-1", "2026-06-01T00:00:00Z", 1780272000])
def test_dates_require_calendar_format(value):
    with pytest.raises(ValidationError):
        TypeAdapter(CalendarDate).validate_python(value)


@pytest.mark.parametrize("value", ["2026-06-01T09:00:00", "2026-06-01", 1780272000, datetime(2026, 6, 1)])
def test_timestamps_require_explicit_timezone(value):
    with pytest.raises(ValidationError):
        TypeAdapter(UtcTimestamp).validate_python(value)


def test_read_serialization_uses_utc_and_json_numbers():
    field = FieldRead(**FIELD, id=10, archived_at=None, created_at="2026-06-01T09:00:00+05:00")
    assert field.area_ha == Decimal("12")
    assert field.timezone == "Asia/Almaty"
    data = json.loads(field.model_dump_json())
    assert data["id"] == "10"
    assert data["area_ha"] == 12
    assert isinstance(data["area_ha"], (int, float))
    assert data["created_at"] == "2026-06-01T04:00:00Z"
    assert FieldCreate.model_json_schema()["properties"]["area_ha"]["type"] == "number"


@pytest.mark.parametrize("schema,values", [
    (UserUpdate, {}), (UserUpdate, {"display_name": None}), (UserUpdate, {"email": "new@example.com"}),
    (UserUpdate, {"display_name": "x" * 101}), (UserUpdate, {"language_code": "en"}),
    (FieldUpdate, {}), (FieldUpdate, {"archived": None}), (FieldUpdate, {"area_ha": 2}),
    (FieldUpdate, {"archived": "false"}), (PlantingUpdate, {}), (PlantingUpdate, {"ended_on": None}),
    (IrrigationLogUpdate, {}), (IrrigationLogUpdate, {"occurred_at": None}),
    (IrrigationLogUpdate, {"applied_mm": None}), (IrrigationLogUpdate, {"efficiency": None}),
])
def test_patch_rejects_empty_immutable_and_nonnullable_fields(schema, values):
    with pytest.raises(ValidationError):
        schema.model_validate(values)


def test_patch_distinguishes_omission_from_explicit_null():
    patch = IrrigationLogUpdate(notes=None)
    assert patch.model_dump(exclude_unset=True) == {"notes": None}
    assert FieldUpdate(archived=False).model_dump(exclude_unset=True) == {"archived": False}
    assert UserUpdate(language_code="kk").model_dump(exclude_unset=True) == {"language_code": "kk"}
    event = IrrigationLogCreate(**IRRIGATION)
    assert "efficiency" not in event.model_fields_set
    assert event.efficiency is None  # The future service must resolve this from the planting.


def test_planting_interval_and_actual_event_dates():
    with pytest.raises(ValidationError):
        PlantingRead(**PLANTING, id="30", field_id="10", ended_on="2026-04-14",
                     balance_start_date="2026-04-15",
                     created_at="2026-04-01T00:00:00Z")
    future = datetime.now(timezone.utc) + timedelta(days=1)
    for schema, payload in [(IrrigationLogCreate, IRRIGATION), (IrrigationLogUpdate, {})]:
        with pytest.raises(ValidationError):
            schema.model_validate({**payload, "occurred_at": future})


def test_recommendation_window_is_fixed_and_internal_values_cannot_be_supplied():
    request = RecommendationRequest(start_date="2026-06-01")
    assert request.days == 7 and request.method == "auto"
    for changes in ({"days": 6}, {"days": 7.0}, {"days": "7"}, {"method": "hybrid"},
                    {"irrigation_mm": 20}, {"input_snapshot": {}}):
        with pytest.raises(ValidationError):
            RecommendationRequest.model_validate({"start_date": "2026-06-01", **changes})


def test_entity_validation_integrates_with_http_error_handler():
    from fastapi.testclient import TestClient
    from backend.application import create_app
    from backend.config import Settings

    app = create_app(Settings(_env_file=None))

    @app.post("/test-soil")
    def create_soil(payload: SoilCreate):
        return payload

    with TestClient(app) as client:
        valid = client.post("/test-soil", json=SOIL)
        assert valid.status_code == 200
        assert valid.json()["field_capacity"] == 0.3
        invalid = client.post("/test-soil", json={**SOIL, "wilting_point": 0.4})
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
        assert invalid.json()["error"]["request_id"] == invalid.headers["X-Request-ID"]
