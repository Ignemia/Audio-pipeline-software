"""Enumerations of the global settings patch."""

from enum import Enum


class PatchValue(Enum):
    """What the reader of a field says instead of a value.

    REFUSED is a value that cannot be used, UNSET one that leaves the field as it is.
    """

    REFUSED = "refused"
    UNSET = "unset"
