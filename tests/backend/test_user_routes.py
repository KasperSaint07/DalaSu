"""Current-account HTTP behavior with an in-memory user store in place of PostgreSQL."""
import pytest

from fake_users import PASSWORD, assert_unauthorized, bearer, login

ME = "/api/v1/users/me"


@pytest.mark.parametrize("method", ["get", "patch"])
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer not-a-jwt"}])
def test_me_requires_bearer_token(client, users, method, headers):
    kwargs = {"json": {"language_code": "ru"}} if method == "patch" else {}
    response = getattr(client, method)(ME, headers=headers, **kwargs)
    assert_unauthorized(response)
    assert all(row.language_code == "kk" for row in users.rows.values())


def test_language_switches_ru_kk_and_back(client):
    headers = bearer(client)  # Registered with "kk".
    for language in ("ru", "kk", "ru"):
        response = client.patch(ME, headers=headers, json={"language_code": language})
        assert response.status_code == 200
        assert response.json()["language_code"] == language
        assert client.get(ME, headers=headers).json()["language_code"] == language


@pytest.mark.parametrize("changes,expected", [
    ({"display_name": "  Бауыржан  "}, {"display_name": "Бауыржан", "language_code": "kk"}),
    ({"language_code": "ru"}, {"display_name": "Алия", "language_code": "ru"}),
    ({"display_name": "Aliya", "language_code": "ru"}, {"display_name": "Aliya", "language_code": "ru"}),
])
def test_partial_update_changes_only_supplied_fields(client, changes, expected):
    headers = bearer(client)
    before = client.get(ME, headers=headers).json()
    response = client.patch(ME, headers=headers, json=changes)
    assert response.status_code == 200
    assert response.json() == before | expected
    assert client.get(ME, headers=headers).json() == before | expected
    assert "password" not in response.text and "hash" not in response.text


def test_display_name_accepts_100_characters(client):
    headers = bearer(client)
    response = client.patch(ME, headers=headers, json={"display_name": "Я" * 100})
    assert response.status_code == 200
    assert response.json()["display_name"] == "Я" * 100


@pytest.mark.parametrize("body", [
    {},
    {"language_code": "en"},
    {"language_code": "RU"},
    {"language_code": None},
    {"display_name": ""},
    {"display_name": "   "},
    {"display_name": None},
    {"display_name": "Я" * 101},
    {"display_name": 42},
])
def test_invalid_updates_are_rejected_unchanged(client, users, body):
    headers = bearer(client)
    before = client.get(ME, headers=headers).json()
    response = client.patch(ME, headers=headers, json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert client.get(ME, headers=headers).json() == before


@pytest.mark.parametrize("body", [
    {"email": "attacker@example.com"},
    {"password": "a-brand-new-password"},
    {"password_hash": "$argon2id$forged"},
    {"is_active": False},
    {"id": "2"},
    {"display_name": "Aliya", "email": "attacker@example.com"},
])
def test_immutable_fields_are_rejected(client, users, body):
    headers = bearer(client)
    before = client.get(ME, headers=headers).json()
    stored = users.rows[1]
    response = client.patch(ME, headers=headers, json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    for value in body.values():
        if isinstance(value, str) and len(value) > 5:  # Short values can occur in request_id.
            assert value not in response.text
    assert users.rows[1] == stored
    assert client.get(ME, headers=headers).json() == before
    assert login(client).status_code == 200
    assert login(client, password="a-brand-new-password").status_code == 401
    assert login(client, email="attacker@example.com", password=PASSWORD).status_code == 401


def test_patch_returns_401_if_account_disappears_after_authentication(client, users):
    headers = bearer(client)
    original_get = users.get_by_id
    users.get_by_id = lambda user_id: (original_get(user_id), users.rows.pop(user_id))[0]
    response = client.patch(ME, headers=headers, json={"language_code": "ru"})
    assert_unauthorized(response)


def test_openapi_documents_patch_me(client):
    operation = client.get("/openapi.json").json()["paths"][ME]["patch"]
    assert operation["security"] == [{"HTTPBearer": []}]
    assert {"200", "401", "422"} <= set(operation["responses"])
