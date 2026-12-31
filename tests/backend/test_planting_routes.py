"""Planting seasons over HTTP against real PostgreSQL (needs DALASU_TEST_DATABASE_URL)."""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from psycopg_pool import ConnectionPool

from backend.repositories import planting_repository
from field_requests import (
    FIELDS, add_field, add_soil, assert_error, created, execute, sign_in,
)


class Season:
    """A signed-in user with one field and soil; crop root depth 1 m, TAW 150 mm."""

    def __init__(self, api, pool, name="alice"):
        self.api, self.pool, self.headers = api, pool, sign_in(api, name)
        self.field_id = add_field(api, self.headers)["id"]
        self.soil_id = add_soil(api, self.headers, self.field_id)["id"]
        self.crop_id = str(execute(pool, "SELECT id FROM crops WHERE root_depth_m = 1 "
                                         "ORDER BY id LIMIT 1")[0][0])
        self.url = f"{FIELDS}/{self.field_id}/plantings"

    def body(self, **changes):
        return {"crop_id": self.crop_id, "soil_id": self.soil_id, "planted_on": "2026-04-15",
                "initial_depletion_mm": 60} | changes

    def post(self, **changes):
        return self.api.post(self.url, headers=self.headers, json=self.body(**changes))

    def get(self, url=None, **params):
        return self.api.get(url or self.url, headers=self.headers, params=params)

    def close(self, planting_id, ended_on):
        execute(self.pool, "UPDATE plantings SET ended_on = %s WHERE id = %s",
                (ended_on, planting_id))

    def count(self):
        return execute(self.pool, "SELECT count(*) FROM plantings")[0][0]


@pytest.fixture(autouse=True)
def remove_seasons(migrated_pool):
    """Seasons reference seeded crops, which blocks the fixture's downgrade to base."""
    yield
    execute(migrated_pool, "DELETE FROM plantings")


@pytest.fixture
def season(api, migrated_pool):
    return Season(api, migrated_pool)


def test_season_survives_a_restart(start_api, migrated_pool):
    with start_api() as api:
        season = Season(api, migrated_pool)
        planting = created(season.post(balance_start_date="2026-06-01", irrigation_efficiency=0.8))
        assert planting.pop("created_at").endswith("Z")
        assert planting == season.body() | {
            "id": planting["id"], "field_id": season.field_id, "balance_start_date": "2026-06-01",
            "ended_on": None, "irrigation_efficiency": 0.8, "current_local_date": "2026-06-01"}
    with start_api() as restarted:
        headers = sign_in(restarted)
        stored = restarted.get(f"{season.url}/{planting['id']}", headers=headers).json()
        assert planting.items() <= stored.items()
        assert restarted.get(season.url, headers=headers).json() == {
            "items": [stored], "next_cursor": None}


def test_defaults(season):
    planting = created(season.post())
    assert planting["balance_start_date"] == planting["planted_on"] == "2026-04-15"
    assert planting["irrigation_efficiency"] == 1


def test_another_users_resources_are_404(season):
    planting_id = created(season.post())["id"]
    bob = Season(season.api, season.pool, "bob")
    url, item = season.url, f"{season.url}/{planting_id}"
    before = season.count()
    for response in (bob.get(url), bob.get(item), bob.get(f"{bob.url}/{planting_id}"),
                     bob.get(f"{bob.url}/999999"),
                     season.api.post(url, headers=bob.headers, json=season.body()),
                     bob.post(soil_id=season.soil_id), bob.post(crop_id="999999"),
                     bob.post(soil_id="999999")):
        assert_error(response, 404, "RESOURCE_NOT_FOUND")
    # Soil and seasons are also bound to their field when both fields have one owner.
    other = add_field(season.api, season.headers)["id"]
    assert_error(season.api.post(f"{FIELDS}/{other}/plantings", headers=season.headers,
                                 json=season.body()), 404, "RESOURCE_NOT_FOUND")
    assert_error(season.get(f"{FIELDS}/{other}/plantings/{planting_id}"), 404, "RESOURCE_NOT_FOUND")
    assert season.count() == before


@pytest.mark.parametrize("changes,fields", [
    ({"planted_on": "2026-06-02"}, ["planted_on", "balance_start_date"]),
    ({"balance_start_date": "2026-06-02"}, ["balance_start_date"]),
    ({"balance_start_date": "2026-04-14"}, ["balance_start_date"]),
    ({"balance_start_date": None}, ["balance_start_date"]),
    ({"initial_depletion_mm": 150.001}, ["initial_depletion_mm"]),
    ({"initial_depletion_mm": -1}, ["initial_depletion_mm"]),
    ({"irrigation_efficiency": 0}, ["irrigation_efficiency"]),
    ({"ended_on": "2026-05-01"}, ["ended_on"]),
])
def test_invalid_season_is_422_and_not_saved(season, changes, fields):
    assert_error(season.post(**changes), 422, "VALIDATION_ERROR", *[f"body.{f}" for f in fields])
    assert season.count() == 0


def test_soil_shallower_than_roots_is_422(season):
    shallow = add_soil(season.api, season.headers, season.field_id, depth_m=0.999)["id"]
    assert_error(season.post(soil_id=shallow), 422, "VALIDATION_ERROR", "body.soil_id")
    exact = add_soil(season.api, season.headers, season.field_id, depth_m=1)["id"]
    created(season.post(soil_id=exact, initial_depletion_mm=150))  # Both limits are inclusive.


def test_today_is_the_fields_local_day(season, clock):
    clock.now = datetime(2026, 6, 1, 18, 59, 59, tzinfo=timezone.utc)  # 23:59:59 in Almaty
    assert_error(season.post(balance_start_date="2026-06-02"), 422, "VALIDATION_ERROR",
                 "body.balance_start_date")
    clock.now = datetime(2026, 6, 1, 19, 0, tzinfo=timezone.utc)
    planting = created(season.post(balance_start_date="2026-06-02"))
    assert planting["current_local_date"] == "2026-06-02"


def test_archived_field_rejects_a_season(season):
    execute(season.pool, "UPDATE fields SET archived_at = now()")
    assert_error(season.post(), 409, "FIELD_ARCHIVED")
    assert season.get().json()["items"] == []


def test_overlap_with_open_and_closed_seasons(season):
    first = created(season.post())["id"]
    for planted_on in ("2026-04-01", "2026-04-15", "2026-05-20"):
        assert_error(season.post(planted_on=planted_on), 409, "PLANTING_OVERLAP")
    season.close(first, "2026-05-10")
    # The new season has no end, so starting before a closed one also overlaps it.
    for planted_on in ("2026-04-01", "2026-04-15", "2026-05-10"):
        assert_error(season.post(planted_on=planted_on), 409, "PLANTING_OVERLAP")
    second = created(season.post(planted_on="2026-05-11"))["id"]

    def ids(**params):
        return [item["id"] for item in season.get(**params).json()["items"]]

    assert ids() == ids(status="all") == [first, second]
    assert ids(status="open") == [second] and ids(status="closed") == [first]
    assert_error(season.get(status="other"), 422, "VALIDATION_ERROR", "query.status")


def test_unique_violation_is_a_conflict_not_a_database_failure(season, monkeypatch):
    created(season.post())
    monkeypatch.setattr(planting_repository, "OVERLAP",
                        "SELECT 1 WHERE %s::bigint IS NULL AND %s::date IS NULL")
    for planted_on in ("2026-04-15", "2026-05-01"):  # (field, date) and one-open-season indexes
        assert_error(season.post(planted_on=planted_on), 409, "PLANTING_OVERLAP")


def test_cursor_is_bound_to_field_and_status(season):
    first = created(season.post())["id"]
    season.close(first, "2026-05-10")
    second = created(season.post(planted_on="2026-05-11"))["id"]
    page = season.get(limit=1).json()
    cursor = page["next_cursor"]
    rest = season.get(limit=1, cursor=cursor).json()
    assert [item["id"] for item in page["items"] + rest["items"]] == [first, second]
    assert rest["next_cursor"] is None
    other = add_field(season.api, season.headers)["id"]
    for response in (season.get(status="open", cursor=cursor),
                     season.get(f"{FIELDS}/{other}/plantings", cursor=cursor),
                     season.get(f"{FIELDS}/{season.field_id}/soil", cursor=cursor)):
        assert_error(response, 422, "VALIDATION_ERROR", "query.cursor")


def test_two_concurrent_posts_create_one_season(season):
    """Both requests queue on the field row lock before either may check for overlaps."""
    field_id = int(season.field_id)
    with (ConnectionPool(season.pool.conninfo, min_size=2, max_size=2) as pool,
          ThreadPoolExecutor(2) as executor, pool.connection() as monitor):
        with pool.connection() as blocker:
            blocker.execute("SELECT 1 FROM fields WHERE id = %s FOR UPDATE", (field_id,))
            # Different dates: only the overlap rule and the lock can reject the loser.
            requests = [executor.submit(season.post, planted_on=day)
                        for day in ("2026-04-15", "2026-04-16")]
            deadline = time.monotonic() + 2
            waiting = 0
            while waiting < 2 and time.monotonic() < deadline:
                waiting = monitor.execute(
                    "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                    "AND datname = current_database()").fetchone()[0]
                monitor.commit()
                time.sleep(0.01)
        responses = [request.result(timeout=10) for request in requests]
    assert waiting == 2
    assert sorted(response.status_code for response in responses) == [201, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert_error(loser, 409, "PLANTING_OVERLAP")
    assert season.count() == 1


def test_migration_backfills_existing_seasons(season):
    created(season.post(balance_start_date="2026-06-01"))
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    command.downgrade(config, "0003")
    assert execute(season.pool, "SELECT 1 FROM information_schema.columns WHERE table_name = "
                                "'plantings' AND column_name = 'balance_start_date'") == []
    command.upgrade(config, "head")
    assert execute(season.pool, "SELECT balance_start_date = planted_on FROM plantings") == [(True,)]
