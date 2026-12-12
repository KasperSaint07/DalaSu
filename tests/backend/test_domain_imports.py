"""Check fresh-process imports and legacy identity across domain boundaries."""
import subprocess
import sys

import pytest


@pytest.mark.parametrize("domain", [
    "auth", "fields", "plantings", "weather", "recommendations", "journal",
])
def test_domain_can_be_imported_first(domain):
    # A fresh interpreter catches cycles hidden by pytest's collection imports.
    code = f'''
from importlib import import_module
import sys

sys.path[:] = {sys.path!r}

models = import_module("backend.modules.{domain}.models")
schemas = import_module("backend.modules.{domain}.schemas")
legacy_models = import_module("backend.models.entities")
legacy_schemas = import_module("backend.schemas.entities")
public_schemas = import_module("backend.schemas")
from backend.database.model_registry import Base

assert set(Base.metadata.tables) == {{
    "users", "fields", "soil", "crops", "plantings", "weather_daily",
    "recommendations", "irrigation_logs",
}}
for module, legacy in [(models, legacy_models), (schemas, legacy_schemas)]:
    for name, value in vars(module).items():
        if isinstance(value, type) and value.__module__ == module.__name__:
            assert getattr(legacy, name) is value
            if module is schemas:
                assert getattr(public_schemas, name) is value
for table in Base.metadata.tables.values():
    for fk in table.foreign_keys:
        assert fk.column.table.metadata is Base.metadata
'''
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
