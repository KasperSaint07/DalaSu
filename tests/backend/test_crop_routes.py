"""GET /api/v1/crops and cursor pagination, with an in-memory catalog."""
import base64
import json
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from backend.dependencies.service_dependencies import get_crop_service
from backend.repositories.crop_repository import CropRecord
from backend.schemas.pagination import MAX_ID, decode_cursor, encode_cursor
from backend.services.crop_service import CropService
from fake_users import assert_unauthorized, bearer

CROPS = "/api/v1/crops"


def crop(crop_id):
    return CropRecord(
        id=crop_id, code=f"crop{crop_id}:test-v1", name_ru="Кукуруза", name_kk="Жүгері",
        kc_initial=Decimal("0.300"), kc_mid=Decimal("1.175"), kc_end=Decimal("0.350"),
        initial_days=30, development_days=40, mid_days=50, late_days=30,
        root_depth_m=Decimal("1.000"), depletion_fraction=Decimal("0.550"),
        source="test fixture", version="test-v1",
        created_at=datetime(2026, 4, 1, 7, 0, tzinfo=timezone.utc))


class InMemoryCrops:
    def __init__(self, count):
        # Gaps in ids prove the cursor uses ids, not offsets.
        self.rows = [crop(crop_id) for crop_id in range(3, 3 + 3 * count, 3)]
        self.calls = []

    def list_after(self, after_id, limit):
        self.calls.append((after_id, limit))
        return [row for row in self.rows if row.id > after_id][:limit]


@pytest.fixture
def catalog():
    return InMemoryCrops(25)


@pytest.fixture
def api(client, catalog):
    service = CropService(catalog)
    client.app.dependency_overrides[get_crop_service] = lambda: service
    return client


@pytest.fixture
def headers(api):
    return bearer(api)


def test_crops_require_a_token(api):
    assert_unauthorized(api.get(CROPS))


def test_crop_item_matches_contract_shape(api, headers):
    item = api.get(CROPS, headers=headers).json()["items"][0]
    assert item == {"id": "3", "code": "crop3:test-v1", "name_ru": "Кукуруза", "name_kk": "Жүгері",
                    "kc_initial": 0.3, "kc_mid": 1.175, "kc_end": 0.35, "initial_days": 30,
                    "development_days": 40, "mid_days": 50, "late_days": 30,
                    "root_depth_m": 1.0, "depletion_fraction": 0.55, "source": "test fixture",
                    "version": "test-v1", "created_at": "2026-04-01T07:00:00Z"}


def test_default_page_and_following_next_cursor(api, headers, catalog):
    first = api.get(CROPS, headers=headers).json()
    assert [item["id"] for item in first["items"]] == [str(i) for i in range(3, 63, 3)]
    second = api.get(CROPS, headers=headers, params={"cursor": first["next_cursor"]}).json()
    assert [item["id"] for item in second["items"]] == [str(i) for i in range(63, 78, 3)]
    assert second["next_cursor"] is None
    assert catalog.calls == [(0, 21), (60, 21)]


@pytest.mark.parametrize("limit,count,has_more", [(1, 1, True), (24, 24, True),
                                                   (25, 25, False), (100, 25, False)])
def test_limit_bounds_page_size(api, headers, limit, count, has_more):
    body = api.get(CROPS, headers=headers, params={"limit": limit}).json()
    assert len(body["items"]) == count
    assert (body["next_cursor"] is not None) == has_more


def test_walking_all_pages_returns_every_crop_once(api, headers, catalog):
    seen, cursor = [], None
    while True:
        params = {"limit": 7} | ({"cursor": cursor} if cursor else {})
        body = api.get(CROPS, headers=headers, params=params).json()
        seen += [int(item["id"]) for item in body["items"]]
        cursor = body["next_cursor"]
        if cursor is None:
            break
    assert seen == [row.id for row in catalog.rows]


def test_empty_catalog_returns_empty_page(api, headers, catalog):
    catalog.rows = []
    assert api.get(CROPS, headers=headers).json() == {"items": [], "next_cursor": None}


@pytest.mark.parametrize("limit", ["0", "101", "-1", "abc", "1.5"])
def test_invalid_limit_is_422(api, headers, limit):
    response = api.get(CROPS, headers=headers, params={"limit": limit})
    assert response.status_code == 422
    assert response.json()["error"]["details"] == [{"field": "query.limit",
                                                    "message": "Invalid value"}]


def b64(value):
    return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")


@pytest.mark.parametrize("cursor", [
    "", "!!!", "not-base64-json", b64([1, 2]), b64("crops"),
    b64({"r": "fields", "after": 3}),        # cursor of another list
    b64({"r": "crops"}), b64({"after": 3}),
    b64({"r": "crops", "after": 3, "x": 1}),
    b64({"r": "crops", "after": "3"}), b64({"r": "crops", "after": True}),
    b64({"r": "crops", "after": 0}), b64({"r": "crops", "after": -3}),
    b64({"r": "crops", "after": MAX_ID + 1}), b64({"r": "crops", "after": 3.0}),
    "A" * 201,
])
def test_invalid_cursor_is_422_and_never_queried(api, headers, catalog, cursor):
    response = api.get(CROPS, headers=headers, params={"cursor": cursor})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == [{"field": "query.cursor",
                                                    "message": "Invalid value"}]
    assert catalog.calls == []


def test_cursor_round_trip_and_resource_binding():
    token = encode_cursor("crops", 42)
    assert "=" not in token and decode_cursor("crops", token) == 42
    assert decode_cursor("crops", encode_cursor("crops", MAX_ID)) == MAX_ID
    with pytest.raises(ValueError):
        decode_cursor("fields", token)


def test_openapi_documents_paged_crop_list(api):
    operation = api.get("/openapi.json").json()["paths"][CROPS]["get"]
    assert operation["security"] == [{"HTTPBearer": []}]
    params = {param["name"]: param for param in operation["parameters"]}
    assert params["limit"]["schema"]["maximum"] == 100 and params["limit"]["schema"]["default"] == 20
    assert {"200", "401", "422"} <= set(operation["responses"])
