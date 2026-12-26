"""Choices side by side, of which one is picked."""

import math
from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_widget import PageWidget


class PageSegments(PageWidget):
    """Every choice has its own colour under the mouse."""

    LOOK: dict[str, Any] = {
        "width": 0, "height": 28, "corner_radius": 6, "border_width": 3, "fg_color": "gray29",
        "selected_color": "#1F6AA5", "selected_hover_color": "#144870",
        "unselected_color": "gray29", "unselected_hover_color": "gray41",
        "text_color": "#DCE4EE", "values": (), "command": None, "state": "normal",
    }

    def __init__(self, parent: Any, **options: Any) -> None:
        """Nothing is picked at first."""
        try:
            super().__init__(parent, **options)
            self.m_value: str = ""
            self.m_at: int = -1  # the choice under the mouse
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageSegments: {exc}") from exc
        finally:
            pass

    def m_widths(self) -> list[float]:
        """Return how wide every choice has to be."""
        try:
            file, size = self.m_get_font()
            look = self.m_options
            side = 2 * self.m_px(max(look["corner_radius"], look["border_width"] + 1)) + 2
            return [max(self.m_px(look["height"]),
                        math.ceil(self.m_window.m_fonts.m_wide(value, file, size)) + side)
                    for value in look["values"]]
        except Exception:
            raise
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Have room for all choices."""
        try:
            return sum(self.m_widths()), self.m_px(self.m_options["height"])
        except Exception:
            raise
        finally:
            pass

    def m_edges(self) -> list[int]:
        """Return where every choice begins, and where the last one ends."""
        try:
            widths = self.m_widths()
            more = (self.m_box[2] - sum(widths)) / max(1, len(widths))
            return [round(sum(widths[:place]) + more * place) for place in range(len(widths) + 1)]
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the ground and every choice in it."""
        try:
            look, high = self.m_options, self.m_box[3]
            file, size = self.m_get_font()
            radius, border = self.m_px(look["corner_radius"]), self.m_px(look["border_width"])
            brush.m_box(0, 0, self.m_box[2], high, look["fg_color"], radius)
            edges = self.m_edges()
            for place, value in enumerate(look["values"]):
                name = "selected" if value == self.m_value else "unselected"
                colour = look[f"{name}_hover_color" if place == self.m_at else f"{name}_color"]
                left, wide = edges[place], edges[place + 1] - edges[place]
                brush.m_box(left + border, border, wide - 2 * border, high - 2 * border, colour,
                            max(0, radius - border))
                text = brush.m_fonts.m_wide(value, file, size)
                brush.m_text(left + round((wide - text) / 2), (high - PageFonts.s_Line(size)) // 2,
                             value, look["text_color"], file, size)
            return bool(edges)
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Mark the choice under the mouse; pick it when the mouse is released there."""
        try:
            edges = self.m_edges()
            at = -1 if kind == "leave" or not self.m_over else next(
                (place for place in range(len(edges) - 1) if edges[place] <= event.x < edges[
                    place + 1]), -1)
            if at != self.m_at:
                self.m_at = at
                self.m_redraw()
            if kind != "release" or at < 0:
                return False
            value = self.m_options["values"][at]
            if value != self.m_value:
                self.m_set(value)
                if self.m_options["command"] is not None:
                    self.m_options["command"](value)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_set(self, value: str) -> bool:
        """Pick a choice without calling the command."""
        try:
            if value == self.m_value:
                return False
            self.m_value = value
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> str:
        """Return what is picked."""
        try:
            return self.m_value
        except Exception:
            raise
        finally:
            pass

    def m_cursor(self) -> str:
        """Show a hand."""
        try:
            return self.HAND
        except Exception:
            raise
        finally:
            pass
