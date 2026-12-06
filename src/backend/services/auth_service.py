"""Registration, login and token-to-user resolution, without HTTP dependencies."""
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from backend.exceptions.domain import InvalidCredentials, NotAuthenticated
from backend.repositories.user_repository import UserRecord
from backend.schemas.entities import UserCreate
from backend.services.password_hasher import PasswordHasher
from backend.services.token_service import IssuedToken, TokenService


class UserStore(Protocol):
    def create(self, email: str, password_hash: str, display_name: str,
               language_code: str) -> UserRecord: ...
    def get_by_email(self, email: str) -> UserRecord | None: ...
    def get_by_id(self, user_id: int) -> UserRecord | None: ...


@dataclass(frozen=True)
class AuthenticatedUser:
    """The current account as seen by routes; carries no password hash."""
    id: int
    email: str
    display_name: str
    language_code: str
    is_active: bool
    created_at: datetime

    @classmethod
    def from_record(cls, record: UserRecord) -> "AuthenticatedUser":
        return cls(id=record.id, email=record.email, display_name=record.display_name,
                   language_code=record.language_code, is_active=record.is_active,
                   created_at=record.created_at)


class AuthService:
    def __init__(self, users: UserStore, hasher: PasswordHasher, tokens: TokenService):
        self.users = users
        self.hasher = hasher
        self.tokens = tokens

    def register(self, data: UserCreate) -> AuthenticatedUser:
        record = self.users.create(
            email=data.email,
            password_hash=self.hasher.hash(data.password.get_secret_value()),
            display_name=data.display_name,
            language_code=data.language_code,
        )
        return AuthenticatedUser.from_record(record)

    def login(self, email: str, password: str) -> IssuedToken:
        record = self.users.get_by_email(email)
        if record is None:
            self.hasher.verify_dummy(password)
            raise InvalidCredentials()
        if not self.hasher.verify(password, record.password_hash) or not record.is_active:
            raise InvalidCredentials()
        return self.tokens.issue(record.id)

    def authenticate(self, token: str) -> AuthenticatedUser:
        record = self.users.get_by_id(self.tokens.user_id(token))
        if record is None:
            raise NotAuthenticated()
        return AuthenticatedUser.from_record(record)
