"""The owner-scoped SQL convention against the real schema (fields, nested plantings).

The repository below is test-only: it shows the query shapes future repositories use,
without adding product endpoints. Runs only with DALASU_TEST_DATABASE_URL.
"""
import pytest

from backend.exceptions.domain import ResourceNotFound
from backend.services.ownership import require_found


class OwnedFieldQueries:
    def __init__(self, pool):
        self.pool = pool

    def _one(self, query, params):
        with self.pool.connection() as conn:
            return conn.execute(query, params).fetchone()

    def get_field(self, field_id, owner_id):
        return self._one("SELECT id, name FROM fields WHERE id = %s AND user_id = %s",
                         (field_id, owner_id))

    def list_fields(self, owner_id):
        with self.pool.connection() as conn:
            return conn.execute("SELECT id, name FROM fields WHERE user_id = %s ORDER BY id",
                                (owner_id,)).fetchall()

    def rename_field(self, field_id, owner_id, name):
        return self._one("UPDATE fields SET name = %s WHERE id = %s AND user_id = %s "
                         "RETURNING id, name", (name, field_id, owner_id))

    def get_planting(self, field_id, planting_id, owner_id):
        return self._one(
            "SELECT p.id, p.field_id FROM plantings p JOIN fields f ON f.id = p.field_id "
            "WHERE p.id = %s AND p.field_id = %s AND f.user_id = %s",
            (planting_id, field_id, owner_id))


def insert(conn, sql, params):
    return conn.execute(sql, params).fetchone()[0]


@pytest.fixture
def seeded(migrated_pool):
    """Alice owns fields 1-2 (planting on field 1); Bob owns field 3 (planting on it)."""
    with migrated_pool.connection() as conn:
        def user(email):
            return insert(conn, "INSERT INTO users (email, password_hash, display_name) "
                                "VALUES (%s, 'h', 'Name') RETURNING id", (email,))

        def field(owner, name):
            return insert(conn, "INSERT INTO fields (user_id, name, area_ha, latitude, longitude) "
                                "VALUES (%s, %s, 1.5, 43.2, 76.9) RETURNING id", (owner, name))

        def planting(field_id, crop_id):
            soil_id = insert(conn, "INSERT INTO soil (field_id, texture, field_capacity, "
                                   "wilting_point, depth_m, source) VALUES "
                                   "(%s, 'loam', 0.3, 0.1, 1.0, 'test') RETURNING id", (field_id,))
            return insert(conn, "INSERT INTO plantings (field_id, crop_id, soil_id, planted_on, "
                                "balance_start_date, initial_depletion_mm) "
                                "VALUES (%s, %s, %s, '2026-05-01', '2026-05-01', 0) "
                                "RETURNING id", (field_id, crop_id, soil_id))

        alice, bob = user("alice@example.com"), user("bob@example.com")
        crop = insert(conn, "INSERT INTO crops (code, name_ru, name_kk, kc_initial, kc_mid, "
                            "kc_end, initial_days, development_days, mid_days, late_days, "
                            "root_depth_m, depletion_fraction, source, version) VALUES "
                            "('wheat', 'п', 'б', 0.3, 1.15, 0.4, 20, 30, 40, 30, 1.0, 0.55, "
                            "'test', 'v1') RETURNING id", ())
        alice_north, alice_east = field(alice, "North"), field(alice, "East")
        bob_south = field(bob, "South")
        ids = dict(alice=alice, bob=bob, alice_north=alice_north, alice_east=alice_east,
                   bob_south=bob_south, alice_planting=planting(alice_north, crop),
                   bob_planting=planting(bob_south, crop))
    return OwnedFieldQueries(migrated_pool), ids


def test_direct_ownership_filters_in_sql(seeded):
    queries, ids = seeded
    assert queries.get_field(ids["alice_north"], ids["alice"]) == (ids["alice_north"], "North")
    assert queries.get_field(ids["bob_south"], ids["alice"]) is None   # someone else's
    assert queries.get_field(10_000, ids["alice"]) is None              # nonexistent
    assert [row[1] for row in queries.list_fields(ids["alice"])] == ["North", "East"]
    with pytest.raises(ResourceNotFound):
        require_found(queries.get_field(ids["bob_south"], ids["alice"]))


def test_owner_scoped_update_cannot_touch_foreign_rows(seeded):
    queries, ids = seeded
    assert queries.rename_field(ids["bob_south"], ids["alice"], "Hijacked") is None
    assert queries.get_field(ids["bob_south"], ids["bob"]) == (ids["bob_south"], "South")
    assert queries.rename_field(ids["alice_east"], ids["alice"], "East 2") == (
        ids["alice_east"], "East 2")


def test_nested_ownership_joins_through_the_parent(seeded):
    queries, ids = seeded
    own = queries.get_planting(ids["alice_north"], ids["alice_planting"], ids["alice"])
    assert own == (ids["alice_planting"], ids["alice_north"])
    # Own planting under a different own field, a foreign planting under own field,
    # a foreign planting under its real field, and a nonexistent planting: all None.
    assert queries.get_planting(ids["alice_east"], ids["alice_planting"], ids["alice"]) is None
    assert queries.get_planting(ids["alice_north"], ids["bob_planting"], ids["alice"]) is None
    assert queries.get_planting(ids["bob_south"], ids["bob_planting"], ids["alice"]) is None
    assert queries.get_planting(ids["alice_north"], 10_000, ids["alice"]) is None
