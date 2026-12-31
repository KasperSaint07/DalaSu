"""Seed migration 0003 (crop catalog fao56-kz-v1): file checks offline, data on a real DB."""
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.exc import IntegrityError

from backend.repositories.crop_repository import CropRepository
from backend.schemas.entities import CropCreate
from backend.schemas.pagination import PageRequest, decode_cursor
from backend.services.crop_service import CropService

ROOT = Path(__file__).resolve().parents[2]
SEED_SQL = ROOT / "db" / "migrations" / "003_seed_crops.sql"
VERSION = "fao56-kz-v1"

# Reviewed values (DAL-52): code -> (name_ru, name_kk, Kc ini/mid/end, stage days, Zr, p).
EXPECTED = {
    "cotton": ("Хлопчатник", "Мақта", "0.350", "1.175", "0.600", (30, 50, 55, 45), "1.000", "0.650"),
    "tomato": ("Томат", "Қызанақ", "0.600", "1.150", "0.800", (35, 40, 50, 30), "0.700", "0.400"),
    "sweet_pepper": ("Сладкий перец", "Тәтті бұрыш", "0.600", "1.050", "0.900", (30, 35, 40, 20),
                     "0.500", "0.300"),
    "maize_grain": ("Кукуруза на зерно", "Дәнді жүгері", "0.300", "1.200", "0.350",
                    (30, 40, 50, 30), "1.000", "0.550"),
    "potato": ("Картофель", "Картоп", "0.500", "1.150", "0.750", (25, 30, 45, 30), "0.400", "0.350"),
    "sugar_beet": ("Сахарная свёкла", "Қант қызылшасы", "0.350", "1.200", "0.700",
                   (50, 40, 50, 40), "0.700", "0.550"),
    "cucumber": ("Огурец", "Қияр", "0.600", "1.000", "0.750", (20, 30, 40, 15), "0.700", "0.500"),
}
GROUP_KC_INI = {"cotton", "tomato", "sweet_pepper", "maize_grain", "potato"}


def test_seed_sql_is_one_statement_safe_for_the_migration_runner():
    sql = SEED_SQL.read_text(encoding="utf-8")
    body = sql.split("BEGIN;", 1)[1].rsplit("COMMIT;", 1)[0]
    # The runner splits on ";", so the only one allowed is the INSERT terminator.
    assert body.count(";") == 1 and body.rstrip().endswith(";")
    assert "%" not in body
    for code in EXPECTED:
        assert f"'{code}:{VERSION}'" in body


def rows(pool):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT code, name_ru, name_kk, kc_initial, kc_mid, kc_end, initial_days, "
            "development_days, mid_days, late_days, root_depth_m, depletion_fraction, "
            "source, version FROM crops ORDER BY id").fetchall()


def test_seed_contains_exactly_the_reviewed_crops(migrated_pool):
    seeded = rows(migrated_pool)
    assert [row[0] for row in seeded] == [f"{code}:{VERSION}" for code in EXPECTED]
    for row in seeded:
        code = row[0].split(":")[0]
        name_ru, name_kk, kc_ini, kc_mid, kc_end, stages, zr, p = EXPECTED[code]
        assert row[1:3] == (name_ru, name_kk)
        assert row[3:6] == (Decimal(kc_ini), Decimal(kc_mid), Decimal(kc_end))
        assert row[6:10] == stages
        assert row[10:12] == (Decimal(zr), Decimal(p))
        source = row[12]
        assert source.startswith("FAO-56 (Allen et al. 1998).") and "Not climate-adjusted" in source
        assert "Table 11" in source and "Table 12" in source and "Table 22" in source
        assert ("group row" in source) == (code in GROUP_KC_INI)
        assert row[13] == VERSION
        # Every seeded row also satisfies the API's crop validation rules.
        CropCreate.model_validate(dict(zip(
            ["code", "name_ru", "name_kk", "kc_initial", "kc_mid", "kc_end", "initial_days",
             "development_days", "mid_days", "late_days", "root_depth_m",
             "depletion_fraction", "source", "version"], row)))


def test_catalog_pages_through_the_real_repository(migrated_pool):
    service = CropService(CropRepository(migrated_pool))
    first, cursor = service.list_crops(PageRequest(limit=3))
    assert len(first) == 3 and cursor is not None
    second, cursor = service.list_crops(PageRequest(limit=3, after_id=decode_cursor("crops", cursor)))
    third, cursor = service.list_crops(PageRequest(limit=3, after_id=decode_cursor("crops", cursor)))
    assert cursor is None and len(third) == 1
    assert [crop.code for crop in first + second + third] == [f"{c}:{VERSION}" for c in EXPECTED]
    everything, cursor = service.list_crops(PageRequest(limit=20))
    assert len(everything) == len(EXPECTED) and cursor is None


def test_seed_downgrades_and_reapplies_cleanly(migrated_pool):
    config = Config(str(ROOT / "alembic.ini"))
    command.downgrade(config, "0002")
    assert rows(migrated_pool) == []
    command.upgrade(config, "head")
    assert len(rows(migrated_pool)) == len(EXPECTED)


def test_seed_downgrade_refuses_while_a_planting_uses_a_crop(migrated_pool):
    with migrated_pool.connection() as conn:
        user = conn.execute("INSERT INTO users (email, password_hash, display_name) "
                            "VALUES ('a@example.com', 'h', 'A') RETURNING id").fetchone()[0]
        field = conn.execute("INSERT INTO fields (user_id, name, area_ha, latitude, longitude) "
                             "VALUES (%s, 'F', 1, 42.3, 69.6) RETURNING id", (user,)).fetchone()[0]
        soil = conn.execute("INSERT INTO soil (field_id, texture, field_capacity, wilting_point, "
                            "depth_m, source) VALUES (%s, 'loam', 0.3, 0.1, 1.2, 't') RETURNING id",
                            (field,)).fetchone()[0]
        conn.execute("INSERT INTO plantings (field_id, crop_id, soil_id, planted_on, "
                     "balance_start_date, initial_depletion_mm) "
                     "SELECT %s, id, %s, '2026-04-20', '2026-04-20', 0 FROM crops "
                     "WHERE code = 'cotton:fao56-kz-v1'", (field, soil))
    try:
        with pytest.raises(IntegrityError, match="foreign key"):
            command.downgrade(Config(str(ROOT / "alembic.ini")), "0002")
        assert len(rows(migrated_pool)) == len(EXPECTED)
    finally:
        # Remove the dependent rows so the fixture's teardown can downgrade to base.
        with migrated_pool.connection() as conn:
            for table in ("plantings", "soil", "fields", "users"):
                conn.execute(f"DELETE FROM {table}")
