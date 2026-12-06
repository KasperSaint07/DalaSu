"""Cursor pagination for collection endpoints (docs/17-api-contract.md, Conventions).

Lists are ordered by ``id ASC``. A cursor is opaque to clients: base64url JSON of
``{"r": <resource>, "after": <last id>}``. The resource tag binds a cursor to its list,
so a cursor from another collection is rejected. Cursors are not signed: they only
move the start of an owner-scoped (or shared) query, never what a caller may see.
Collections with filters must add them to the cursor payload and compare them too.
"""
import base64
import binascii
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Query
from fastapi.exceptions import RequestValidationError

MAX_ID = 9223372036854775807
DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_CURSOR_LENGTH = 200


@dataclass(frozen=True)
class PageRequest:
    limit: int
    after_id: int = 0  # Ids are positive, so 0 means "from the start".


def encode_cursor(resource: str, after_id: int) -> str:
    payload = json.dumps({"r": resource, "after": after_id}, separators=(",", ":"))
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")


def decode_cursor(resource: str, cursor: str) -> int:
    """Return the last id of the previous page, or raise ValueError for any bad cursor."""
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        payload = json.loads(raw.decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("Malformed cursor") from exc
    if not isinstance(payload, dict) or set(payload) != {"r", "after"}:
        raise ValueError("Malformed cursor")
    after = payload["after"]
    if payload["r"] != resource or type(after) is not int or not 0 < after <= MAX_ID:
        raise ValueError("Cursor does not belong to this list")
    return after


def page_params(resource: str) -> Callable[..., PageRequest]:
    """A dependency parsing ``limit`` and ``cursor`` for the named collection."""

    def dependency(
        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT, description="Page size")] = DEFAULT_LIMIT,
        cursor: Annotated[str | None, Query(max_length=MAX_CURSOR_LENGTH,
                                            description="next_cursor of the previous page")] = None,
    ) -> PageRequest:
        if cursor is None:
            return PageRequest(limit=limit)
        try:
            return PageRequest(limit=limit, after_id=decode_cursor(resource, cursor))
        except ValueError:
            # Same 422 VALIDATION_ERROR envelope as other invalid query parameters.
            raise RequestValidationError([{"type": "value_error", "loc": ("query", "cursor"),
                                           "msg": "Invalid cursor", "input": None}]) from None

    return dependency
