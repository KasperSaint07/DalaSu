"""In-memory user store and HTTP helpers shared by the auth and user route tests."""
from dataclasses import replace
from datetime import datetime, timezone
from itertools import count

from backend.exceptions.domain import EmailAlreadyExists
from backend.repositories.user_repository import PROFILE_COLUMNS, UserRecord

# 64 bytes so the HS512 algorithm-confusion case raises no key-length warning.
SECRET = "route-test-jwt-secret-" + "0123456789abcdef" * 2 + "0123456789"
PASSWORD = "correct-horse-battery"
REGISTRATION = {"email": " Farmer@Example.COM ", "password": PASSWORD,
                "display_name": " Алия ", "language_code": "kk"}


class InMemoryUsers:
    """Mirrors UserRepository's contract, including its profile-column guard."""

    def __init__(self):
        self.rows: dict[int, UserRecord] = {}
        self.ids = count(1)

    def create(self, email, password_hash, display_name, language_code):
        if any(row.email == email for row in self.rows.values()):
            raise EmailAlreadyExists()
        record = UserRecord(id=next(self.ids), email=email, password_hash=password_hash,
                            display_name=display_name, language_code=language_code,
                            is_active=True, created_at=datetime.now(timezone.utc))
        self.rows[record.id] = record
        return record

    def get_by_email(self, email):
        return next((row for row in self.rows.values() if row.email == email), None)

    def get_by_id(self, user_id):
        return self.rows.get(user_id)

    def update_profile(self, user_id, changes):
        if not changes or set(changes) - set(PROFILE_COLUMNS):
            raise ValueError("Unsupported profile columns")
        if user_id not in self.rows:
            return None
        self.rows[user_id] = replace(self.rows[user_id], **changes)
        return self.rows[user_id]


def register(client, **overrides):
    return client.post("/api/v1/auth/register", json={**REGISTRATION, **overrides})


def login(client, email="farmer@example.com", password=PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def bearer(client) -> dict[str, str]:
    """Register the default user if needed and return its Authorization header."""
    if login(client).status_code != 200:
        register(client)
    return {"Authorization": f"Bearer {login(client).json()['access_token']}"}


def assert_unauthorized(response, code="UNAUTHORIZED"):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == code
