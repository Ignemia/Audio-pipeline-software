"""TextEnum, and the enumerations that host packages below each other share."""

from enum import Enum
from typing import Self


class TextEnum(Enum):
    """Members have text values; reading ignores case and surrounding spaces."""

    @classmethod
    def s_TryFromStr(cls, raw: object) -> Self | None:
        """Return the member for a text, or None."""
        try:
            if not isinstance(raw, str):
                return None
            wanted = raw.strip().lower()
            for member in cls:
                if str(member.value).lower() == wanted:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass


class RuntimeEnvironmentMode(TextEnum):
    """Execution environment mode controlling full workstation vs implemented-only nodes."""

    FULL_WORKSTATION = "full_workstation"
    IMPLEMENTED_ONLY = "implemented_only"
