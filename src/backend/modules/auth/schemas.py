"""Auth domain schemas."""
from backend.schemas.base import DatabaseId, DisplayName, EntitySchema, LanguageCode, NonEmptyText, PartialUpdateSchema, UtcTimestamp
from pydantic import BeforeValidator, EmailStr, Field, SecretStr
from typing import Annotated


def normalize_email(value):
    if isinstance(value, str):
        return value.strip().lower()
    return value


NormalizedEmail = Annotated[EmailStr, BeforeValidator(normalize_email)]


Password = Annotated[SecretStr, Field(min_length=12, max_length=128)]


class UserCreate(EntitySchema):
    email: NormalizedEmail
    password: Password = Field(exclude=True, repr=False)
    display_name: DisplayName
    language_code: LanguageCode = "ru"


class LoginRequest(EntitySchema):
    email: NormalizedEmail
    # Length rules apply at registration; login only bounds the hashing input.
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)] = Field(
        exclude=True, repr=False)


class UserUpdate(PartialUpdateSchema):
    display_name: DisplayName | None = None
    language_code: LanguageCode | None = None


class UserRead(EntitySchema):
    id: DatabaseId
    email: NormalizedEmail
    display_name: NonEmptyText
    language_code: LanguageCode
    created_at: UtcTimestamp
