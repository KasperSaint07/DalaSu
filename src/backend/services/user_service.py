"""Current-account profile changes, without HTTP dependencies."""
from typing import Protocol

from backend.exceptions.domain import NotAuthenticated
from backend.repositories.user_repository import UserRecord
from backend.schemas.entities import UserUpdate
from backend.services.auth_service import AuthenticatedUser


class ProfileStore(Protocol):
    def update_profile(self, user_id: int, changes: dict[str, str]) -> UserRecord | None: ...


class UserService:
    def __init__(self, users: ProfileStore):
        self.users = users

    def update_profile(self, user: AuthenticatedUser, update: UserUpdate) -> AuthenticatedUser:
        record = self.users.update_profile(user.id, update.model_dump(exclude_unset=True))
        if record is None:
            # The account disappeared after the token was checked.
            raise NotAuthenticated()
        return AuthenticatedUser.from_record(record)
