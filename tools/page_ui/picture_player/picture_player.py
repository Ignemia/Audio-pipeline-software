"""Draws the steps of a DrawnPicture with the graphics card."""

import math
from typing import Any

from tools.page_ui.drawn_picture import DrawnPicture
from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_fonts import PageFonts


class PicturePlayer:
    """Has a method for every step that the pages use, with the arguments of PIL."""

    ARC_STEP: float = 12.0  # degrees between two points of an arc

    def __init__(self, brush: PageBrush, factor: float) -> None:
        """factor is how large the picture is shown."""
        try:
            self.__m_brush: PageBrush = brush
            self.__m_factor: float = factor
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PicturePlayer: {exc}") from exc
        finally:
            pass

    def m_play(self, picture: DrawnPicture) -> int:
        """Draw all steps; returns how many there were."""
        try:
            for _, name, given, named in picture.m_steps:
                getattr(self, "m_" + name)(*given, **named)
            return len(picture.m_steps)
        except Exception:
            raise
        finally:
            pass

    def m_points(self, places: Any) -> list[tuple[float, float]]:
        """Return places, written flat or as pairs, in the size that is shown."""
        try:
            flat = [float(part) for place in places
                    for part in (place if isinstance(place, (tuple, list)) else (place,))]
            return [(flat[at] * self.__m_factor, flat[at + 1] * self.__m_factor)
                    for at in range(0, len(flat), 2)]
        except Exception:
            raise
        finally:
            pass

    def m_line(self, places: Any, fill: Any = None, width: int = 1, joint: Any = None) -> bool:
        """Draw a line."""
        try:
            del joint
            return self.__m_brush.m_line(
                self.m_points(places), fill, max(1.0, width * self.__m_factor))
        except Exception:
            raise
        finally:
            pass

    def m_ellipse(self, box: Any, fill: Any = "", outline: Any = "", width: int = 1) -> bool:
        """Draw a circle; the pages have no other ellipses."""
        try:
            (left, top), (right, bottom) = self.m_points(box)
            return self.__m_brush.m_circle(
                ((left + right) / 2, (top + bottom) / 2), (right - left) / 2, fill or "",
                outline or "", max(1.0, width * self.__m_factor))
        except Exception:
            raise
        finally:
            pass

    def m_arc(self, box: Any, start: float, end: float, fill: Any, width: int = 1) -> bool:
        """Draw a part of a circle; 0 is on the right, and degrees grow clockwise."""
        try:
            (left, top), (right, bottom) = self.m_points(box)
            thick = max(1.0, width * self.__m_factor)
            radius = (right - left - thick) / 2
            parts = max(2, math.ceil((end - start) / self.ARC_STEP))
            ways = [math.radians(start + (end - start) * part / parts) for part in range(parts + 1)]
            return self.__m_brush.m_line(
                [((left + right) / 2 + radius * math.cos(way),
                  (top + bottom) / 2 + radius * math.sin(way)) for way in ways], fill, thick)
        except Exception:
            raise
        finally:
            pass

    def m_polygon(self, places: Any, fill: Any) -> bool:
        """Fill the room between a curve and the level line of the last two places."""
        try:
            points = self.m_points(places)
            base, curve, at = points[-1][1], points[:-2], 0
            first, top = round(curve[0][0]), None
            for x in range(round(curve[0][0]), round(curve[-1][0]) + 1):
                while at < len(curve) - 2 and curve[at + 1][0] <= x:
                    at += 1
                (left, high), (right, low) = curve[at], curve[at + 1]
                share = min(1.0, max(0.0, (x + 0.5 - left) / max(1e-6, right - left)))
                now = round(high + share * (low - high))
                if now != top:
                    if top is not None:
                        self.__m_brush.m_box(first, top, x - first, base - top, fill)
                    first, top = x, now
            return top is not None and self.__m_brush.m_box(
                first, top, curve[-1][0] - first, base - top, fill)
        except Exception:
            raise
        finally:
            pass

    def m_rectangle(self, box: Any, fill: Any) -> bool:
        """Fill a rectangle."""
        try:
            (left, top), (right, bottom) = self.m_points(box)
            return self.__m_brush.m_box(left, top, right - left, bottom - top, fill)
        except Exception:
            raise
        finally:
            pass

    def m_rounded_rectangle(self, box: Any, radius: float, fill: Any, outline: Any) -> bool:
        """Fill a rectangle with round corners and an edge."""
        try:
            (left, top), (right, bottom) = self.m_points(box)
            wide, high, bend = right - left, bottom - top, radius * self.__m_factor
            self.__m_brush.m_box(left, top, wide, high, outline, bend)
            return self.__m_brush.m_box(left + 1, top + 1, wide - 2, high - 2, fill, bend - 1)
        except Exception:
            raise
        finally:
            pass

    def m_text(self, place: Any, text: str, fill: Any, font: Any, anchor: str = "la",
               align: str = "left") -> bool:
        """Write a text; anchor says which part of it lies at the place."""
        try:
            fonts, size = self.__m_brush.m_fonts, font.m_size * self.__m_factor
            lines, line = text.split("\n"), PageFonts.s_Line(size)
            widths = [fonts.m_wide(part, font.m_file, size) for part in lines]
            whole, high = max(widths), line * len(lines)
            x, y = self.m_points(place)[0]
            x -= {"l": 0.0, "m": whole / 2, "r": whole}[anchor[0]]
            y -= {"a": 0.0, "m": high / 2, "d": float(high)}[anchor[1]]
            for part, wide in zip(lines, widths, strict=True):
                away = {"left": 0.0, "center": (whole - wide) / 2}.get(align, whole - wide)
                self.__m_brush.m_text(x + away, y, part, fill, font.m_file, size)
                y += line
            return True
        except Exception:
            raise
        finally:
            pass
