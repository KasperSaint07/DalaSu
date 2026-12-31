"""Validation contracts and rules for base."""
import re
from collections.abc import Mapping
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, ClassVar, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    StringConstraints,
    WithJsonSchema,
    model_validator,
)


class EntitySchema(BaseModel):
    model_config = ConfigDict(
        extra="forbid", from_attributes=True, allow_inf_nan=False,
        hide_input_in_errors=True, validate_default=True,
    )


class PartialUpdateSchema(EntitySchema):
    """Omission means unchanged; explicit null is allowed only for named fields."""
    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="before")
    @classmethod
    def validate_patch(cls, values):
        if isinstance(values, Mapping):
            if not values:
                raise ValueError("At least one property must be supplied")
            for name, value in values.items():
                if value is None and name not in cls.nullable_fields:
                    raise ValueError(f"{name} cannot be null")
        return values


def parse_identifier(value):
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,18}", value):
        return int(value)
    if type(value) is int:
        return value
    raise ValueError("Expected a positive bigint identifier")


DatabaseId = Annotated[
    int, Field(strict=True, gt=0, le=9223372036854775807),
    BeforeValidator(parse_identifier), PlainSerializer(str, return_type=str, when_used="json"),
]


# Path parameter form of DatabaseId: malformed/out-of-range IDs fail with 422 before
# any query, so they cannot surface as database errors. Documented as a decimal string.
ResourceId = Annotated[
    DatabaseId,
    WithJsonSchema({"type": "string", "pattern": "^[1-9][0-9]{0,18}$",
                    "description": "Positive bigint identifier as a decimal string"}),
]


def reject_nul(value: str) -> str:
    """PostgreSQL text cannot store NUL; reject it as invalid input, not a database failure."""
    if "\x00" in value:
        raise ValueError("Text must not contain NUL characters")
    return value


NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, strict=True),
                         AfterValidator(reject_nul)]


DISPLAY_NAME_MAX_LENGTH = 100


# Input-only limit (after trimming); read projections accept any stored nonempty name.
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1,
                                               max_length=DISPLAY_NAME_MAX_LENGTH, strict=True)]


LanguageCode = Literal["ru", "kk"]


PositiveDays = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


def require_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError("Expected a finite number")
    return value


def database_decimal(precision: int, scale: int, **bounds):
    """Preserve NUMERIC precision in Python; serialize measurements as JSON numbers."""
    json_bounds = {dict(ge="minimum", gt="exclusiveMinimum", le="maximum", lt="exclusiveMaximum")[key]: value
                   for key, value in bounds.items()}
    return Annotated[
        Decimal, Field(max_digits=precision, decimal_places=scale, allow_inf_nan=False, **bounds),
        BeforeValidator(require_number),
        PlainSerializer(float, return_type=float, when_used="json"),
        WithJsonSchema({"type": "number", "description": f"Finite NUMERIC({precision},{scale}) value",
                        **json_bounds}),
    ]


PositiveDepth = database_decimal(5, 3, gt=0)


NonnegativeDepthMM = database_decimal(9, 3, ge=0)


PositiveDepthMM = database_decimal(9, 3, gt=0)


Efficiency = database_decimal(4, 3, gt=0, le=1)


def validate_calendar_date(value):
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value
    raise ValueError("Expected a calendar date in YYYY-MM-DD format")


CalendarDate = Annotated[date, BeforeValidator(validate_calendar_date)]


def validate_timestamp(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})", value
    ):
        return value
    raise ValueError("Expected an RFC 3339 timestamp with a time-zone offset")


UtcTimestamp = Annotated[
    AwareDatetime, BeforeValidator(validate_timestamp),
    AfterValidator(lambda value: value.astimezone(timezone.utc)),
]


def validate_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise ValueError("Unknown IANA time zone") from exc
    return value


TimeZoneName = Annotated[NonEmptyText, AfterValidator(validate_timezone)]
