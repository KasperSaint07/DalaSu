"""Fields and soil over HTTP against real PostgreSQL (needs DALASU_TEST_DATABASE_URL)."""
from datetime import datetime, timezone

import pytest

from field_requests import FIELD, FIELDS, SOIL, add_field, add_soil, assert_error, execute, sign_in


def archive(pool, field_id):
    execute(pool, "UPDATE fields SET archived_at = now() WHERE id = %s", (field_id,))


def test_field_and_soil_survive_a_restart(start_api):
    with start_api() as api:
        headers = sign_in(api)
        response = api.post(FIELDS, headers=headers, json=FIELD)
        assert response.status_code == 201
        field = response.json()
        assert response.headers["Location"] == f"{FIELDS}/{field['id']}"
        assert field.pop("created_at").endswith("Z")
        assert field == FIELD | {"id": field["id"], "name": "Северное поле", "archived_at": None,
                                 "current_local_date": "2026-06-01"}
        soil = add_soil(api, headers, field["id"])
        assert SOIL.items() <= soil.items() and soil["field_id"] == field["id"]
    with start_api() as restarted:
        headers = sign_in(restarted)
        stored = restarted.get(response.headers["Location"], headers=headers)
        assert stored.status_code == 200 and stored.json() == response.json()
        listed = restarted.get(f"{FIELDS}/{field['id']}/soil", headers=headers)
        assert listed.json() == {"items": [soil], "next_cursor": None}


def test_optional_field_and_soil_values(api):
    headers = sign_in(api)
    body = {key: FIELD[key] for key in ("name", "area_ha", "latitude", "longitude")}
    field = api.post(FIELDS, headers=headers, json=body).json()
    assert field["elevation_m"] is None and field["timezone"] == "Asia/Almaty"
    assert add_soil(api, headers, field["id"], sampled_on=None)["sampled_on"] is None


@pytest.mark.parametrize("now,almaty,utc", [
    (datetime(2026, 6, 1, 18, 59, 59, tzinfo=timezone.utc), "2026-06-01", "2026-06-01"),
    (datetime(2026, 6, 1, 19, 0, tzinfo=timezone.utc), "2026-06-02", "2026-06-01"),
    (datetime(2026, 6, 2, 0, 0, tzinfo=timezone.utc), "2026-06-02", "2026-06-02"),
])
def test_current_local_date_changes_at_local_midnight(api, clock, now, almaty, utc):
    headers = sign_in(api)
    clock.now = now
    # Tokens use the real clock, so only field days follow the fixed one.
    ids = [add_field(api, headers, timezone=zone)["id"] for zone in ("Asia/Almaty", "UTC")]
    dates = [api.get(f"{FIELDS}/{field_id}", headers=headers).json()["current_local_date"]
             for field_id in ids]
    assert dates == [almaty, utc]
    items = api.get(FIELDS, headers=headers).json()["items"]
    assert [item["current_local_date"] for item in items] == [almaty, utc]


def test_another_users_field_is_404(api, migrated_pool):
    alice, bob = sign_in(api), sign_in(api, "bob")
    field_id = add_field(api, alice)["id"]
    for target in (field_id, "999999"):
        assert_error(api.get(f"{FIELDS}/{target}", headers=bob), 404, "RESOURCE_NOT_FOUND")
        assert_error(api.get(f"{FIELDS}/{target}/soil", headers=bob), 404, "RESOURCE_NOT_FOUND")
        assert_error(api.post(f"{FIELDS}/{target}/soil", headers=bob, json=SOIL),
                     404, "RESOURCE_NOT_FOUND")
    archive(migrated_pool, field_id)  # An archived foreign field must not reveal its state.
    assert_error(api.post(f"{FIELDS}/{field_id}/soil", headers=bob, json=SOIL),
                 404, "RESOURCE_NOT_FOUND")
    assert api.get(FIELDS, headers=bob).json()["items"] == []
    assert execute(migrated_pool, "SELECT count(*) FROM soil") == [(0,)]


@pytest.mark.parametrize("changes,where", [
    ({"wilting_point": 0.3}, "body"), ({"wilting_point": 0.4}, "body"),
    ({"field_capacity": 1.1}, "body.field_capacity"), ({"field_capacity": 30}, "body.field_capacity"),
    ({"depth_m": 0}, "body.depth_m"), ({"texture": "  "}, "body.texture"),
    ({"source": "a\x00b"}, "body.source"), ({"field_id": "1"}, "body.field_id"),
])
def test_invalid_soil_is_rejected_and_not_saved(api, migrated_pool, changes, where):
    headers = sign_in(api)
    field_id = add_field(api, headers)["id"]
    response = api.post(f"{FIELDS}/{field_id}/soil", headers=headers, json=SOIL | changes)
    assert_error(response, 422, "VALIDATION_ERROR", where)
    assert execute(migrated_pool, "SELECT count(*) FROM soil") == [(0,)]


def test_invalid_field_values_are_422(api):
    headers = sign_in(api)
    for changes, where in [({"area_ha": 0}, "area_ha"), ({"latitude": 91}, "latitude"),
                           ({"timezone": "America"}, "timezone"), ({"timezone": None}, "timezone"),
                           ({"name": "\x00"}, "name"), ({"user_id": "1"}, "user_id")]:
        assert_error(api.post(FIELDS, headers=headers, json=FIELD | changes),
                     422, "VALIDATION_ERROR", f"body.{where}")
    for path in ("0", "0/soil", "0/plantings"):
        assert_error(api.get(f"{FIELDS}/{path}", headers=headers),
                     422, "VALIDATION_ERROR", "path.field_id")
    assert_error(api.get(FIELDS, headers=headers, params={"archived": "maybe"}),
                 422, "VALIDATION_ERROR", "query.archived")


def test_archived_field_is_readable_but_rejects_soil(api, migrated_pool):
    headers = sign_in(api)
    active, archived = (add_field(api, headers)["id"] for _ in range(2))
    archive(migrated_pool, archived)

    def ids(**params):
        return [item["id"] for item in api.get(FIELDS, headers=headers, params=params).json()["items"]]

    assert ids() == ids(archived="false") == [active]
    assert ids(archived="true") == [archived]
    assert api.get(f"{FIELDS}/{archived}", headers=headers).json()["archived_at"].endswith("Z")
    assert api.get(f"{FIELDS}/{archived}/soil", headers=headers).status_code == 200
    assert_error(api.post(f"{FIELDS}/{archived}/soil", headers=headers, json=SOIL),
                 409, "FIELD_ARCHIVED")


def test_pages_and_cursors_are_bound_to_their_filters(api):
    headers = sign_in(api)
    ids = [add_field(api, headers)["id"] for _ in range(3)]
    first = api.get(FIELDS, headers=headers, params={"limit": 2}).json()
    cursor = first["next_cursor"]
    second = api.get(FIELDS, headers=headers, params={"limit": 2, "cursor": cursor}).json()
    assert [item["id"] for item in first["items"] + second["items"]] == ids
    assert second["next_cursor"] is None
    assert_error(api.get(FIELDS, headers=headers, params={"archived": True, "cursor": cursor}),
                 422, "VALIDATION_ERROR", "query.cursor")

    soils = [add_soil(api, headers, ids[0])["id"] for _ in range(2)]
    url = f"{FIELDS}/{ids[0]}/soil"
    page = api.get(url, headers=headers, params={"limit": 1}).json()
    rest = api.get(url, headers=headers, params={"cursor": page["next_cursor"]}).json()
    assert [item["id"] for item in page["items"] + rest["items"]] == soils
    for other in (f"{FIELDS}/{ids[1]}/soil", FIELDS, "/api/v1/crops"):
        assert_error(api.get(other, headers=headers, params={"cursor": page["next_cursor"]}),
                     422, "VALIDATION_ERROR", "query.cursor")
