import pytest

from backend.exceptions.domain import DatabaseUnavailable
from backend.services.health_check_service import HealthCheckService


def test_readiness_requires_successful_repository_check():
    class Repository:
        available = True
        checked = False

        def check_database(self):
            self.checked = True
            if not self.available:
                raise DatabaseUnavailable()

    repository = Repository()
    service = HealthCheckService(repository)
    assert service.readiness() == "ok"
    assert repository.checked
    repository.available = False
    with pytest.raises(DatabaseUnavailable):
        service.readiness()
