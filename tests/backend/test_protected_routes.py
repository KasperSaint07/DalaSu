"""Route protection and the ownership pattern, proven with a test-only owned resource.

"Notes" (owned by a user) and their "items" (nested under a note) stand in for fields
and plantings. The store mirrors the SQL convention: every lookup takes the owner id.
"""
import re
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import APIRouter
from pydantic import BaseModel

from backend.dependencies.auth_dependencies import CurrentUser
from backend.routes.routes import protected_v1_router
from backend.schemas.base import ResourceId
from backend.services.ownership import require_found
from fake_users import SECRET, assert_unauthorized, login, register

NOTES = "/api/v1/test-notes"
PUBLIC_ROUTES = {("POST", "/api/v1/auth/register"), ("POST", "/api/v1/auth/login")}


@dataclass(frozen=True)
class Note:
    id: int
    owner_id: int
    title: str


@dataclass(frozen=True)
class Item:
    id: int
    note_id: int
    text: str


class OwnedNotes:
    """In-memory analogue of an owner-scoped repository (see services/ownership.py)."""

    def __init__(self):
        self.notes: dict[int, Note] = {}
        self.items: dict[int, Item] = {}
        self.queried_ids: list[int] = []

    def add(self, owner_id, title, *item_texts):
        note = Note(len(self.notes) + 1, owner_id, title)
        self.notes[note.id] = note
        for text in item_texts:
            item = Item(len(self.items) + 1, note.id, text)
            self.items[item.id] = item
        return note

    # SELECT ... FROM notes WHERE owner_id = %s ORDER BY id
    def list_owned(self, owner_id):
        return [note for note in self.notes.values() if note.owner_id == owner_id]

    # SELECT ... FROM notes WHERE id = %s AND owner_id = %s
    def get_owned(self, note_id, owner_id):
        self.queried_ids.append(note_id)
        note = self.notes.get(note_id)
        return note if note and note.owner_id == owner_id else None

    # SELECT i.* FROM items i JOIN notes n ON n.id = i.note_id
    #  WHERE i.id = %s AND i.note_id = %s AND n.owner_id = %s
    def get_owned_item(self, note_id, item_id, owner_id):
        item = self.items.get(item_id)
        if item is None or item.note_id != note_id or self.get_owned(note_id, owner_id) is None:
            return None
        return item

    # UPDATE notes SET title = %s WHERE id = %s AND owner_id = %s RETURNING ...
    def rename_owned(self, note_id, owner_id, title):
        note = self.get_owned(note_id, owner_id)
        if note is None:
            return None
        self.notes[note_id] = replace(note, title=title)
        return self.notes[note_id]


class NoteRead(BaseModel):
    id: str
    title: str


class Rename(BaseModel):
    title: str


def notes_router(store: OwnedNotes) -> APIRouter:
    router = APIRouter(prefix="/test-notes")

    @router.get("/guard-only")
    def guard_only():
        """Declares no user parameter: protected only by the router-level guard."""
        return {"ok": True}

    @router.get("")
    def list_notes(user: CurrentUser) -> list[NoteRead]:
        return [NoteRead(id=str(n.id), title=n.title) for n in store.list_owned(user.id)]

    @router.get("/{note_id}")
    def read_note(note_id: ResourceId, user: CurrentUser) -> NoteRead:
        note = require_found(store.get_owned(note_id, user.id))
        return NoteRead(id=str(note.id), title=note.title)

    @router.patch("/{note_id}")
    def rename_note(note_id: ResourceId, body: Rename, user: CurrentUser) -> NoteRead:
        note = require_found(store.rename_owned(note_id, user.id, body.title))
        return NoteRead(id=str(note.id), title=note.title)

    @router.get("/{note_id}/items/{item_id}")
    def read_item(note_id: ResourceId, item_id: ResourceId, user: CurrentUser) -> dict:
        item = require_found(store.get_owned_item(note_id, item_id, user.id))
        return {"id": str(item.id), "text": item.text}

    return router


@pytest.fixture
def store():
    return OwnedNotes()


@pytest.fixture
def api(client, store):
    """The shared client with the test router mounted exactly like a feature module."""
    client.app.include_router(notes_router(store), prefix=protected_v1_router.prefix,
                              dependencies=protected_v1_router.dependencies)
    return client


def auth(client, email):
    register(client, email=email)
    return {"Authorization": f"Bearer {login(client, email=email).json()['access_token']}"}


@pytest.fixture
def alice(api):
    return auth(api, "alice@example.com")  # user id 1


@pytest.fixture
def bob(api):
    return auth(api, "bob@example.com")  # user id 2


def token(subject="1", issued=None):
    issued = issued or datetime.now(timezone.utc)
    return jwt.encode({"sub": subject, "iat": issued, "exp": issued + timedelta(hours=1)},
                      SECRET, algorithm="HS256")


# --- Protection with a single dependency ------------------------------------------

@pytest.mark.parametrize("path", [f"{NOTES}/guard-only", NOTES])
@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer not-a-jwt"},
    {"Authorization": f"Bearer {token(issued=datetime.now(timezone.utc) - timedelta(hours=2))}"},
    {"Authorization": "Basic Zm9vOmJhcg=="},
])
def test_missing_invalid_or_expired_token_is_401(api, alice, path, headers):
    assert_unauthorized(api.get(path, headers=headers))


def test_valid_token_reaches_guarded_routes(api, alice):
    assert api.get(f"{NOTES}/guard-only", headers=alice).json() == {"ok": True}
    assert api.get(NOTES, headers=alice).status_code == 200


def test_inactive_user_is_401(api, users, alice):
    users.rows[1] = replace(users.rows[1], is_active=False)
    assert_unauthorized(api.get(f"{NOTES}/guard-only", headers=alice))


def test_auth_runs_before_path_validation(api, store):
    # Anonymous callers learn nothing, not even whether an ID is well-formed.
    assert_unauthorized(api.get(f"{NOTES}/not-an-id"))
    assert store.queried_ids == []


def audit_api_routes(client):
    """Call every /api/v1 operation without a token; return (checked, unprotected)."""
    checked, unprotected = set(), set()
    # OpenAPI is the public route listing (included routers are nested, not flattened).
    client.app.openapi_schema = None
    for template, operations in client.app.openapi()["paths"].items():
        if not template.startswith("/api/v1/"):
            continue
        path = re.sub(r"\{[^}]+\}", "1", template)  # e.g. /fields/{field_id} -> /fields/1
        for method, operation in operations.items():
            key = (method.upper(), template)
            checked.add(key)
            response = client.request(key[0], path, json={})
            if key in PUBLIC_ROUTES:
                continue
            if (response.status_code != 401 or "WWW-Authenticate" not in response.headers
                    or operation.get("security") != [{"HTTPBearer": []}]):
                unprotected.add(key)
    return checked, unprotected


def test_every_api_route_except_register_and_login_requires_a_token(client):
    checked, unprotected = audit_api_routes(client)
    assert unprotected == set()
    assert PUBLIC_ROUTES <= checked
    assert {("GET", "/api/v1/users/me"), ("PATCH", "/api/v1/users/me")} <= checked
    for method, path in PUBLIC_ROUTES:
        assert client.request(method, path, json={}).status_code != 401


def test_route_audit_flags_a_route_mounted_outside_the_protected_router(client):
    leaky = APIRouter(prefix="/api/v1/leaky")

    @leaky.get("/{item_id}")
    def forgot_protection(item_id: ResourceId):
        return {"id": item_id}

    client.app.include_router(leaky)
    assert audit_api_routes(client)[1] == {("GET", "/api/v1/leaky/{item_id}")}


# --- Ownership ----------------------------------------------------------------------

def test_owner_reads_and_lists_only_their_resources(api, store, alice, bob):
    store.add(1, "Alice north")
    store.add(2, "Bob south")
    assert api.get(f"{NOTES}/1", headers=alice).json() == {"id": "1", "title": "Alice north"}
    assert api.get(NOTES, headers=alice).json() == [{"id": "1", "title": "Alice north"}]
    assert api.get(NOTES, headers=bob).json() == [{"id": "2", "title": "Bob south"}]


def comparable(response):
    body = response.json()
    body["error"].pop("request_id")
    headers = {k: v for k, v in response.headers.items()
               if k.lower() not in {"x-request-id", "content-length"}}
    return response.status_code, body, headers


def test_foreign_and_missing_resources_are_indistinguishable(api, store, alice, bob):
    store.add(2, "Bob south", "Bob's item")
    foreign = api.get(f"{NOTES}/1", headers=alice)
    missing = api.get(f"{NOTES}/999", headers=alice)
    unknown_url = api.get("/api/v1/no-such-resource", headers=alice)
    assert foreign.status_code == 404
    assert foreign.json()["error"] == {"code": "RESOURCE_NOT_FOUND", "message": "Resource not found",
                                       "details": [], "request_id": foreign.headers["X-Request-ID"]}
    assert comparable(foreign) == comparable(missing) == comparable(unknown_url)
    assert "WWW-Authenticate" not in foreign.headers
    assert "Bob" not in foreign.text


def test_foreign_update_is_404_and_changes_nothing(api, store, alice, bob):
    store.add(2, "Bob south")
    foreign = api.patch(f"{NOTES}/1", headers=alice, json={"title": "Hijacked"})
    missing = api.patch(f"{NOTES}/999", headers=alice, json={"title": "Hijacked"})
    assert comparable(foreign) == comparable(missing)
    assert foreign.status_code == 404
    assert store.notes[1].title == "Bob south"
    assert api.patch(f"{NOTES}/1", headers=bob, json={"title": "Renamed"}).status_code == 200


def test_nested_ids_must_belong_to_the_parent_and_owner(api, store, alice, bob):
    store.add(1, "Alice north", "north item")   # note 1, item 1
    store.add(1, "Alice east", "east item")     # note 2, item 2
    store.add(2, "Bob south", "bob item")       # note 3, item 3
    assert api.get(f"{NOTES}/1/items/1", headers=alice).json() == {"id": "1", "text": "north item"}
    reference = comparable(api.get(f"{NOTES}/1/items/999", headers=alice))
    for path in (f"{NOTES}/1/items/2",   # own item under a different own note
                 f"{NOTES}/1/items/3",   # someone else's item under own note
                 f"{NOTES}/3/items/3"):  # someone else's note and item
        response = api.get(path, headers=alice)
        assert response.status_code == 404
        assert comparable(response) == reference


@pytest.mark.parametrize("raw_id", ["abc", "0", "-1", "01", "1.0", "1e3", "9223372036854775808",
                                    "99999999999999999999"])
def test_malformed_ids_are_422_and_never_queried(api, store, alice, raw_id):
    response = api.get(f"{NOTES}/{raw_id}", headers=alice)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == [{"field": "path.note_id",
                                                    "message": "Invalid value"}]
    assert store.queried_ids == []


def test_largest_bigint_id_is_accepted(api, store, alice):
    assert api.get(f"{NOTES}/9223372036854775807", headers=alice).status_code == 404
    assert store.queried_ids == [9223372036854775807]


def test_openapi_documents_protection_and_string_ids(api):
    operation = api.get("/openapi.json").json()["paths"][f"{NOTES}/{{note_id}}"]["get"]
    assert operation["security"] == [{"HTTPBearer": []}]
    schema = operation["parameters"][0]["schema"]
    assert schema["type"] == "string" and schema["pattern"] == "^[1-9][0-9]{0,18}$"
