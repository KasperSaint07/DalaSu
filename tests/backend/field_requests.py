"""Request bodies and HTTP helpers for the field, soil and planting tests."""
from fake_users import PASSWORD, login, register

FIELDS = "/api/v1/fields"
FIELD = {"name": " Северное поле ", "area_ha": 12, "latitude": 43.25, "longitude": 76.95,
         "elevation_m": 800, "timezone": "Asia/Almaty"}
SOIL = {"texture": "loam", "field_capacity": 0.3, "wilting_point": 0.15, "depth_m": 1.2,
        "source": "manual", "sampled_on": "2026-04-01"}


def sign_in(client, name="alice"):
    email = f"{name}@example.com"
    if login(client, email).status_code != 200:
        assert register(client, email=email, password=PASSWORD).status_code == 201
    return {"Authorization": f"Bearer {login(client, email).json()['access_token']}"}


def created(response):
    assert response.status_code == 201, response.text
    return response.json()


def add_field(client, headers, **changes):
    return created(client.post(FIELDS, headers=headers, json=FIELD | changes))


def add_soil(client, headers, field_id, **changes):
    return created(client.post(f"{FIELDS}/{field_id}/soil", headers=headers, json=SOIL | changes))


def execute(pool, sql, params=()):
    with pool.connection() as conn:
        cursor = conn.execute(sql, params)
        return cursor.fetchall() if cursor.description else None


def assert_error(response, status, code, *fields):
    assert response.status_code == status, response.text
    error = response.json()["error"]
    assert error["code"] == code
    assert [detail["field"] for detail in error["details"]] == list(fields)
