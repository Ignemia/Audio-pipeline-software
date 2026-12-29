"""One product line: how its names look, and from which number on it is low or high."""

import re
from dataclasses import dataclass
from typing import ClassVar

from src.hardware.enums import PartRating


@dataclass(frozen=True)
class ChipLimit:
    """A limit is written like the chip, "70 Ti": its number, then its suffix.

    A pattern without a number group stands for a line that is as fast throughout.
    """

    SUFFIX_RANKS: ClassVar[dict[str, int]] = {
        "SUPER": 1,
        "XT": 1,
        "TI": 2,
        "XTX": 2,
        "TI SUPER": 3,
    }

    m_pattern: str
    m_low_up_to: str = "0"  # this chip and all below it are low
    m_high_from: str = ""  # this chip and all above it are high
    m_fixed: PartRating = PartRating.MIDDLE  # the class of a line without a number

    @staticmethod
    def c_PositionOf(number: str, suffix: str) -> int:
        """Return the place of a chip in its line: by the number, then by the suffix."""
        try:
            rank = ChipLimit.SUFFIX_RANKS.get(" ".join(suffix.upper().split()), 0)
            return int(number) * 10 + rank
        except Exception:
            raise
        finally:
            pass

    def m_rate(self, name: str) -> PartRating:
        """Return the class of a chip; UNKNOWN when the name is not of this line."""
        try:
            found = re.search(self.m_pattern, name, re.IGNORECASE)
            if found is None:
                return PartRating.UNKNOWN
            parts = found.groupdict()
            if parts.get("number") is None:
                return self.m_fixed
            position = self.c_PositionOf(parts["number"], parts.get("suffix") or "")
            low_number, _, low_suffix = self.m_low_up_to.partition(" ")
            if position <= self.c_PositionOf(low_number, low_suffix):
                return PartRating.LOW
            high_number, _, high_suffix = self.m_high_from.partition(" ")
            if self.m_high_from and position >= self.c_PositionOf(high_number, high_suffix):
                return PartRating.HIGH
            return PartRating.MIDDLE
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass
