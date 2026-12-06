"""Issue and verify signed JWT access tokens (PyJWT, HS256)."""
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt

from backend.exceptions.domain import NotAuthenticated


@dataclass(frozen=True)
class IssuedToken:
    access_token: str
    expires_in: int


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TokenService:
    def __init__(self, secret_key: str, algorithm: str, expire_minutes: int,
                 now: Callable[[], datetime] = utc_now):
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._lifetime = timedelta(minutes=expire_minutes)
        self._now = now

    def issue(self, user_id: int) -> IssuedToken:
        issued_at = self._now()
        claims = {"sub": str(user_id), "iat": issued_at, "exp": issued_at + self._lifetime}
        token = jwt.encode(claims, self._secret_key, algorithm=self._algorithm)
        return IssuedToken(access_token=token, expires_in=int(self._lifetime.total_seconds()))

    def user_id(self, token: str) -> int:
        """Return the token's user id, or raise NotAuthenticated without saying why."""
        try:
            claims = jwt.decode(token, self._secret_key, algorithms=[self._algorithm],
                                options={"require": ["sub", "iat", "exp"]})
        except jwt.InvalidTokenError as exc:
            raise NotAuthenticated() from exc
        subject = claims["sub"]
        if not isinstance(subject, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", subject):
            raise NotAuthenticated()
        return int(subject)
