"""Offline regression coverage for ownership links used by Alembic."""
from backend.database.model_registry import Base


def test_all_foreign_keys_are_registered_without_manual_initialization():
    links = {
        (table.name, tuple(fk.column_keys), tuple(element.target_fullname for element in fk.elements))
        for table in Base.metadata.tables.values()
        for fk in table.foreign_key_constraints
    }
    assert len(links) == 10
    assert ("plantings", ("soil_id", "field_id"), ("soil.id", "soil.field_id")) in links
    assert ("recommendations", ("planting_id", "field_id"),
            ("plantings.id", "plantings.field_id")) in links
    assert ("recommendations", ("weather_id", "field_id", "target_date"),
            ("weather_daily.id", "weather_daily.field_id", "weather_daily.weather_date")) in links
    assert ("irrigation_logs", ("recommendation_id", "planting_id"),
            ("recommendations.id", "recommendations.planting_id")) in links
    # Force resolution of every referenced table/column, not only its string name.
    for table in Base.metadata.tables.values():
        for fk in table.foreign_key_constraints:
            assert fk.ondelete == "RESTRICT"
            assert all(element.column.table.name in Base.metadata.tables for element in fk.elements)
