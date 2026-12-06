"""Ownership rules for user-owned resources (fields and everything nested under them).

1. Filter by owner in SQL. Repository methods take the owner's id and put it in the
   WHERE clause (directly, or through a JOIN to ``fields`` for nested resources), e.g.

       SELECT ... FROM fields WHERE id = %s AND user_id = %s
       SELECT p.* FROM plantings p JOIN fields f ON f.id = p.field_id
        WHERE p.id = %s AND p.field_id = %s AND f.user_id = %s
       UPDATE fields SET ... WHERE id = %s AND user_id = %s RETURNING ...

   Another user's row is never loaded, lists and writes use the same rule, and there
   is no gap between a check and the write.
2. A missing row means "not found" whether the ID does not exist or belongs to someone
   else: call ``require_found`` and let ResourceNotFound become 404 RESOURCE_NOT_FOUND.
   Never return 403 and never put ownership details in errors or logs.
"""
from typing import TypeVar

from backend.exceptions.domain import ResourceNotFound

T = TypeVar("T")


def require_found(record: T | None) -> T:
    """Return an owner-scoped query result, or raise ResourceNotFound (404) for None."""
    if record is None:
        raise ResourceNotFound()
    return record
