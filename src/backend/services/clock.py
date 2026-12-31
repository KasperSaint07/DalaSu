"""Current time as an injectable dependency, and calendar days in a field's time zone."""
from collections.abc import Callable
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def local_date(now: datetime, timezone_name: str) -> date:
    """The calendar day at ``now`` (an aware datetime) in an IANA time zone."""
    return now.astimezone(ZoneInfo(timezone_name)).date()
