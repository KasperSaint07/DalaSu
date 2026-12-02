import pytest

from backend.exceptions.domain import DatabaseUnavailable
from backend.models.health import HealthStatus
from backend.services.health import HealthService


def test_readiness_requires_successful_repository_check():
    class Repository:
        available = True
        checked = False

        def check_database(self):
            self.checked = True
            if not self.available:
                raise DatabaseUnavailable()

    repository = Repository()
    service = HealthService(repository)
    assert service.readiness() == HealthStatus.OK
    assert repository.checked
    repository.available = False
    with pytest.raises(DatabaseUnavailable):
        service.readiness()
