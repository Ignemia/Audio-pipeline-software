"""One product line: how its names look, and from which number on it is low or high."""

import re
from dataclasses import dataclass
from typing import ClassVar

from src.hardware.enums import PartRating


@dataclass(frozen=True)
class ChipLimit:
    """The position of a chip in its line is its number times ten plus the rank of its suffix.

    A pattern without a number stands for a line that is as fast throughout.
    """

    SUFFIX_RANKS: ClassVar[dict[str, int]] = {
        "SUPER": 1,
        "XT": 1,
        "TI": 2,
        "XTX": 2,
        "TI SUPER": 3,
    }

    m_pattern: str
    m_low_up_to: int = 0
    m_high_from: int | None = None

    def m_rate(self, name: str) -> PartRating:
        """Return the class of a chip; UNKNOWN when the name is not of this line."""
        try:
            found = re.search(self.m_pattern, name, re.IGNORECASE)
            if found is None:
                return PartRating.UNKNOWN
            parts = found.groupdict()
            suffix = " ".join((parts.get("suffix") or "").upper().split())
            position = int(parts.get("number") or 1) * 10 + self.SUFFIX_RANKS.get(suffix, 0)
            if position <= self.m_low_up_to:
                return PartRating.LOW
            if self.m_high_from is not None and position >= self.m_high_from:
                return PartRating.HIGH
            return PartRating.MIDDLE
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass
