import pytest

TEST_JWT_SECRET = "test-only-jwt-secret-0123456789abcdefghij"


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch):
    """Every backend test app gets a known signing key without reading .env."""
    monkeypatch.setenv("DALASU_JWT_SECRET_KEY", TEST_JWT_SECRET)
    return TEST_JWT_SECRET
