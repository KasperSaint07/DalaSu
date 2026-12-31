class DatabaseUnavailable(Exception):
    """The database cannot serve application queries."""


class EmailAlreadyExists(Exception):
    """An account with the normalized email already exists."""


class InvalidCredentials(Exception):
    """Login failed; deliberately does not say whether the email exists."""


class NotAuthenticated(Exception):
    """The bearer token is missing, invalid, expired or names an unusable account."""


class FieldArchived(Exception):
    """Nested writes are rejected while the field is archived."""


class PlantingOverlap(Exception):
    """The new season overlaps an existing season of the same field."""


class RuleViolation(Exception):
    """A valid request body breaks rules that need stored data: (body field, message) pairs."""

    def __init__(self, errors: list[tuple[str, str]]):
        super().__init__(errors)
        self.errors = errors


class ResourceNotFound(Exception):
    """The resource does not exist or is not visible to the current user.

    Deliberately one error for both cases, so responses never reveal whether an ID exists.
    """
