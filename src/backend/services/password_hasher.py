"""Argon2 password hashing; plain passwords are never stored or logged."""
from functools import cached_property

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher


class PasswordHasher:
    def __init__(self):
        self._hash = PasswordHash((Argon2Hasher(),))

    def hash(self, password: str) -> str:
        return self._hash.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        return self._hash.verify(password, password_hash)

    @cached_property
    def _dummy_hash(self) -> str:
        return self._hash.hash("dalasu-timing-equalization-password")

    def verify_dummy(self, password: str) -> None:
        """Spend the same work as a real check when the account does not exist."""
        self._hash.verify(password, self._dummy_hash)
