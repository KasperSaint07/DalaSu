from contextlib import contextmanager

import pytest
from psycopg import OperationalError
from psycopg_pool import PoolTimeout

from backend.exceptions.domain import DatabaseUnavailable
from backend.repositories.database_health_repository import DatabaseHealthRepository


@pytest.mark.parametrize("failure", [OperationalError("private"), PoolTimeout("private")])
def test_driver_failures_become_domain_errors(failure):
    class Pool:
        @contextmanager
        def connection(self):
            raise failure
            yield  # Mark as a context manager without opening a real connection.

    with pytest.raises(DatabaseUnavailable) as result:
        DatabaseHealthRepository(Pool()).check_database()
    assert str(result.value) == ""
    assert result.value.__cause__ is failure
