"""Answers of WindowsComApartmentScope."""

from enum import Enum


class ComApartmentResult(Enum):
    """What CoInitializeEx gave the calling thread."""

    OWNED = "owned"
    ALREADY_OTHER_MODE = "already_other_mode"
    FAILED = "failed"
    NOT_WINDOWS = "not_windows"
