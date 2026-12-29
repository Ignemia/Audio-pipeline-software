"""What a settings import did with a field."""

from enum import Enum


class ImportAction(Enum):
    """Disposition recorded for every field a tolerant settings import examined."""

    APPLIED = "applied"
    CLAMPED = "clamped"
    REJECTED = "rejected"
    SKIPPED = "skipped"
