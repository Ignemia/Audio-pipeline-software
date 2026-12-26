"""Draws into a part of a Dear PyGui window."""

from typing import Any

from tools.page_ui.page_colours import PageColours
from tools.page_ui.page_fonts import PageFonts


class PageBrush:
    """All places are in pixels from a corner that is given at the start."""

    def __init__(
        self, library: Any, fonts: PageFonts, node: int | str, corner: tuple[float, float]
    ) -> None:
        """Draw into a node of a drawing."""
        try:
            self.m_ui: Any = library
            self.m_fonts: PageFonts = fonts
            self.m_node: int | str = node
            self.m_corner: tuple[float, float] = corner
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageBrush: {exc}") from exc
        finally:
            pass

    def m_at(self, x: float, y: float) -> tuple[float, float]:
        """Return a place as the drawing counts it."""
        try:
            return self.m_corner[0] + x, self.m_corner[1] + y
        except Exception:
            raise
        finally:
            pass

    def m_box(
        self, x: float, y: float, wide: float, high: float, colour: Any, radius: float = 0.0
    ) -> bool:
        """Fill a rectangle with round corners."""
        try:
            tone = PageColours.s_Colour(colour)
            if wide <= 0 or high <= 0 or not tone[3]:
                return False
            self.m_ui.draw_rectangle(
                self.m_at(x, y), self.m_at(x + wide, y + high), color=(0, 0, 0, 0), fill=tone,
                thickness=0, rounding=min(radius, wide / 2, high / 2), parent=self.m_node)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_frame(
        self, size: tuple[int, int], radius: float, border: int, inside: Any, edge: Any
    ) -> bool:
        """Fill a rectangle with an edge of its own colour inside it."""
        try:
            wide, high = size
            if border:
                self.m_box(0, 0, wide, high, edge, radius)
            return self.m_box(border, border, wide - 2 * border, high - 2 * border, inside,
                              max(0.0, radius - border))
        except Exception:
            raise
        finally:
            pass

    def m_text(
        self, x: float, y: float, text: str, colour: Any, file: str, size: float
    ) -> float:
        """Write a line with its upper left corner at a place; returns how wide it is."""
        try:
            line, start = PageFonts.s_Load(size, file), x
            y -= int(line - PageFonts.s_Line(size)) // 2
            for part, used in self.m_fonts.m_runs(text, file):
                if part.strip():
                    item = self.m_ui.draw_text(
                        self.m_at(x, y), part, size=line, color=PageColours.s_Colour(colour),
                        parent=self.m_node)
                    self.m_ui.bind_item_font(item, self.m_fonts.m_font(used, line))
                x += self.m_fonts.m_wide(part, used, size)
            return x - start
        except Exception:
            raise
        finally:
            pass

    def m_line(self, points: list[tuple[float, float]], colour: Any, thick: float) -> bool:
        """Draw a line through some places."""
        try:
            if len(points) < 2:
                return False
            tone, places = PageColours.s_Colour(colour), [self.m_at(x, y) for x, y in points]
            if len(places) == 2:
                self.m_ui.draw_line(*places, color=tone, thickness=thick, parent=self.m_node)
            else:
                self.m_ui.draw_polyline(places, color=tone, thickness=thick, parent=self.m_node)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_circle(
        self, middle: tuple[float, float], radius: float, inside: Any, edge: Any = "",
        thick: float = 1.0,
    ) -> bool:
        """Draw a circle; the edge lies inside the radius."""
        try:
            fill, line = PageColours.s_Colour(inside), PageColours.s_Colour(edge)
            if fill[3]:
                self.m_ui.draw_circle(self.m_at(*middle), radius, color=(0, 0, 0, 0), fill=fill,
                                      thickness=0, parent=self.m_node)
            if line[3]:
                self.m_ui.draw_circle(self.m_at(*middle), radius - thick / 2, color=line,
                                      thickness=thick, parent=self.m_node)
            return True
        except Exception:
            raise
        finally:
            pass
