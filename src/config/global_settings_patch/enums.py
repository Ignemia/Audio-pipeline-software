"""Enumerations of the global settings patch."""

from enum import Enum


class PatchValue(Enum):
    """REFUSED marks a value that the reader of its field cannot use."""

    REFUSED = "refused"
