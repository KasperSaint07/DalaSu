class DatabaseUnavailable(Exception):
    """The database cannot serve application queries."""


class EmailAlreadyExists(Exception):
    """An account with the normalized email already exists."""


class InvalidCredentials(Exception):
    """Login failed; deliberately does not say whether the email exists."""


class NotAuthenticated(Exception):
    """The bearer token is missing, invalid, expired or names an unusable account."""
