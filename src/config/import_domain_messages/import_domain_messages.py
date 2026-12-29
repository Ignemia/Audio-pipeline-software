"""Reason and bound wording templates rendered into report entries."""


class ImportDomainMessages:
    """Reason and bound wording templates rendered into report entries."""

    BOUNDS_TEMPLATE: str = "{minimum} to {maximum}"
    MINIMUM_TEMPLATE: str = "at least {minimum}"
    MAXIMUM_TEMPLATE: str = "at most {maximum}"
    UNBOUNDED_TEMPLATE: str = "another value"
    MEMBER_JOINER: str = ", "
    NUMERIC_EXPECTED: str = "This must be a number"
    INTEGER_EXPECTED: str = "This must be a whole number"
    BOOLEAN_EXPECTED: str = "This must be true or false"
    STRING_EXPECTED: str = "This must be a text"
    LIST_EXPECTED: str = "This must be a list of numbers"
    TEXT_LIST_EXPECTED: str = "This must be a list of texts"
    ENUM_EXPECTED: str = "This must be one of the known values"

