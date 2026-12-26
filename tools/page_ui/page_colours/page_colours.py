"""Colours and names of fonts, as Dear PyGui needs them."""

from typing import Any


class PageColours:
    """Understands what the pages write: "#rrggbb", "gray41", "transparent" and tuples."""

    CLEAR: str = "transparent"
    KNOWN: dict[str, tuple[int, int, int, int]] = {"": (0, 0, 0, 0), CLEAR: (0, 0, 0, 0)}

    @staticmethod
    def s_Colour(colour: Any) -> tuple[int, int, int, int]:
        """Return red, green, blue and how solid, from 0 to 255."""
        try:
            if isinstance(colour, str):
                if colour not in PageColours.KNOWN:
                    PageColours.KNOWN[colour] = PageColours.s_Read(colour)
                return PageColours.KNOWN[colour]
            red, green, blue, *solid = colour
            return int(red), int(green), int(blue), int(solid[0]) if solid else 255
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Read(colour: str) -> tuple[int, int, int, int]:
        """Read a written colour; raises ValueError for one that is not known."""
        try:
            if colour.startswith("gray"):
                grey = round(2.55 * int(colour.removeprefix("gray")))
                return grey, grey, grey, 255
            red, green, blue = bytes.fromhex(colour.removeprefix("#"))
            return red, green, blue, 255
        except Exception:
            raise
        finally:
            pass
