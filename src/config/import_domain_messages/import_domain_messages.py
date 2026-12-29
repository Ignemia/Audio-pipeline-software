"""Reason and bound wording templates rendered into report entries."""


class ImportDomainMessages:
    """Reason and bound wording templates rendered into report entries."""

    BOUNDS_TEMPLATE: str = "[{minimum}, {maximum}]"
    MINIMUM_TEMPLATE: str = "at least {minimum}"
    MAXIMUM_TEMPLATE: str = "at most {maximum}"
    UNBOUNDED_TEMPLATE: str = "the supported range"
    MEMBER_JOINER: str = ", "
    NUMERIC_EXPECTED: str = "Expected a finite number"
    INTEGER_EXPECTED: str = "Expected a finite integer"
    BOOLEAN_EXPECTED: str = "Expected true or false"
    STRING_EXPECTED: str = "Expected a text string"
    LIST_EXPECTED: str = "Expected a non-empty list of finite numbers"
    TEXT_LIST_EXPECTED: str = "Expected a list of strings"
    ENUM_EXPECTED: str = "Expected one of the supported values"

