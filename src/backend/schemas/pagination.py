"""Cursor pagination for collection endpoints (docs/17-api-contract.md, Conventions).

Lists are ordered by ``id ASC``. A cursor is opaque to clients: base64url JSON of
``{"r": <resource>, "after": <last id>}``. The resource tag binds a cursor to its list,
so a cursor from another collection is rejected. Cursors are not signed: they only
move the start of an owner-scoped (or shared) query, never what a caller may see.
Filtered or nested lists also store their filters under ``"f"`` (including the parent id),
so a cursor used with another filter or another parent is rejected.
"""
import base64
import binascii
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any, TypeVar

from fastapi import Depends, Query
from fastapi.exceptions import RequestValidationError

MAX_ID = 9223372036854775807
DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_CURSOR_LENGTH = 200

T = TypeVar("T")


@dataclass(frozen=True)
class PageRequest:
    limit: int
    after_id: int = 0  # Ids are positive, so 0 means "from the start".
    filters: Mapping[str, Any] = field(default_factory=dict)


def encode_cursor(resource: str, after_id: int, filters: Mapping[str, Any] | None = None) -> str:
    payload = {"r": resource, "after": after_id} | ({"f": dict(filters)} if filters else {})
    encoded = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(encoded).decode().rstrip("=")


def decode_cursor(resource: str, cursor: str, filters: Mapping[str, Any] | None = None) -> int:
    """Return the last id of the previous page, or raise ValueError for any bad cursor."""
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        payload = json.loads(raw.decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("Malformed cursor") from exc
    expected_keys = {"r", "after"} | ({"f"} if filters else set())
    if not isinstance(payload, dict) or set(payload) != expected_keys:
        raise ValueError("Malformed cursor")
    after = payload["after"]
    if payload["r"] != resource or type(after) is not int or not 0 < after <= MAX_ID:
        raise ValueError("Cursor does not belong to this list")
    if filters and payload["f"] != dict(filters):
        raise ValueError("Cursor belongs to a list with other filters")
    return after


def split_page(resource: str, rows: Sequence[T], page: PageRequest) -> tuple[list[T], str | None]:
    """Items and next cursor from a query that asked for ``page.limit + 1`` rows."""
    items = list(rows[:page.limit])
    has_more = len(rows) > page.limit
    return items, encode_cursor(resource, items[-1].id, page.filters) if has_more else None


def no_filters() -> dict[str, Any]:
    return {}


def page_params(resource: str,
                filters: Callable[..., dict[str, Any]] = no_filters) -> Callable[..., PageRequest]:
    """A dependency parsing ``limit`` and ``cursor`` for the named collection.

    ``filters`` is a dependency returning the JSON-compatible values the cursor is bound to.
    """

    def dependency(
        bound: Annotated[dict[str, Any], Depends(filters)],
        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT, description="Page size")] = DEFAULT_LIMIT,
        cursor: Annotated[str | None, Query(max_length=MAX_CURSOR_LENGTH,
                                            description="next_cursor of the previous page")] = None,
    ) -> PageRequest:
        if cursor is None:
            return PageRequest(limit=limit, filters=bound)
        try:
            return PageRequest(limit=limit, after_id=decode_cursor(resource, cursor, bound),
                               filters=bound)
        except ValueError:
            # Same 422 VALIDATION_ERROR envelope as other invalid query parameters.
            raise RequestValidationError([{"type": "value_error", "loc": ("query", "cursor"),
                                           "msg": "Invalid cursor", "input": None}]) from None

    return dependency
