"""A button that opens a list of choices."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_widget import PageWidget


class PageMenu(PageWidget):
    """The list lies above everything else until something is picked or pressed elsewhere."""

    LOOK: dict[str, Any] = {
        "width": 140, "height": 28, "corner_radius": 6, "fg_color": "#1F6AA5",
        "button_color": "#144870", "button_hover_color": "#203A4F", "text_color": "#DCE4EE",
        "dropdown_fg_color": "gray20", "dropdown_hover_color": "gray28",
        "dropdown_text_color": "gray90", "values": (), "command": None, "state": "normal",
    }
    LIST_FONT: tuple[str, int] = ("Segoe UI", 13)
    LEAST_LETTERS: int = 18  # of the list's width
    SPACE: int = 4  # around a choice
    SIDE: int = 22  # before a choice
    BELOW: int = 3
    ARROW: float = 2.4  # how thick it is

    def __init__(self, parent: Any, **options: Any) -> None:
        """The first choice is shown."""
        try:
            super().__init__(parent, **options)
            self.m_value: str = next(iter(self.m_options["values"]), "")
            self.m_at: int = -1  # the choice under the mouse
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageMenu: {exc}") from exc
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Have room for the text beside the arrow."""
        try:
            file, size = self.m_get_font()
            wide, high = super().m_natural()
            text = self.m_window.m_fonts.m_wide(self.m_value, file, size)
            return max(wide, text + self.m_px(self.m_options["corner_radius"]) + high + self.m_px(
                self.BELOW)), high
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the shown choice and the arrow."""
        try:
            look, (wide, high) = self.m_options, self.m_box[2:]
            radius = self.m_px(look["corner_radius"])
            side = look["button_hover_color" if self.m_over else "button_color"]
            brush.m_box(0, 0, wide, high, side, radius)
            brush.m_box(0, 0, wide - high, high, look["fg_color"], radius)
            if side != look["fg_color"]:
                brush.m_box(wide - high - radius, 0, radius, high, look["fg_color"])
            file, size = self.m_get_font()
            brush.m_text(radius, (high - PageFonts.s_Line(size)) // 2, self.m_value,
                         look["text_color"], file, size)
            x, y, half = wide - high / 2, high / 2, high / 7
            brush.m_line([(x - half, y - half / 2), (x, y + half / 2), (x + half, y - half / 2)],
                         look["text_color"], self.ARROW * self.m_window.m_scale)
            return self.m_over
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Open or close the list; it does not matter where it is pressed."""
        try:
            del event
            if kind in ("enter", "leave"):
                return self.m_redraw()
            if kind != "press" or self.m_options["state"] != "normal":
                return False
            self.m_at = -1
            return bool(self.m_window.m_open_menu(self))
        except Exception:
            raise
        finally:
            pass

    def m_list_box(self) -> tuple[int, int, int, int]:
        """Return where the list lies in the window: below, or above when there is no room."""
        try:
            file, size = self.m_list_font()
            fonts, line = self.m_window.m_fonts, self.m_line()
            letters = fonts.m_wide(" ", file, size) * self.LEAST_LETTERS
            wide = max([letters, *(fonts.m_wide(value, file, size)
                                   for value in self.m_options["values"])])
            left, top, _, high = self.m_box
            need = line * len(self.m_options["values"]) + 2 * self.m_px(self.BELOW)
            below = top + high + self.m_px(self.BELOW)
            if below + need > self.m_window.m_box[3]:
                below = max(0, top - need - self.m_px(self.BELOW))
            return left, below, round(wide) + 2 * self.m_px(self.SIDE), need
        except Exception:
            raise
        finally:
            pass

    def m_list_font(self) -> tuple[str, float]:
        """Return the file and size of the letters in the list."""
        try:
            family, size = self.LIST_FONT
            return PageFonts.s_File((family, size, "")), size * self.m_window.m_scale
        except Exception:
            raise
        finally:
            pass

    def m_line(self) -> int:
        """Return how high a choice in the list is."""
        try:
            return PageFonts.s_Line(self.m_list_font()[1]) + 2 * self.m_px(self.SPACE)
        except Exception:
            raise
        finally:
            pass

    def m_draw_list(self, brush: PageBrush) -> bool:
        """Draw the open list."""
        try:
            look, box, line = self.m_options, self.m_list_box(), self.m_line()
            file, size = self.m_list_font()
            brush.m_frame(box[2:], 0, 1, look["dropdown_fg_color"], look["dropdown_hover_color"])
            for place, value in enumerate(look["values"]):
                top = self.m_px(self.BELOW) + place * line
                if place == self.m_at:
                    brush.m_box(1, top, box[2] - 2, line, look["dropdown_hover_color"])
                brush.m_text(self.m_px(self.SIDE), top + self.m_px(self.SPACE), value,
                             look["dropdown_text_color"], file, size)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_find(self, x: int, y: int) -> int:
        """Return the choice at a place of the window, -1 without one."""
        try:
            left, top, wide, _ = self.m_list_box()
            at = (y - top - self.m_px(self.BELOW)) // self.m_line()
            return at if left <= x < left + wide and 0 <= at < len(self.m_options["values"]) else -1
        except Exception:
            raise
        finally:
            pass

    def m_choose(self, at: int) -> bool:
        """Take a choice of the list and call the command."""
        try:
            if at < 0:
                return False
            self.m_set(self.m_options["values"][at])
            if self.m_options["command"] is not None:
                self.m_options["command"](self.m_value)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_set(self, value: str) -> bool:
        """Show a choice without calling the command."""
        try:
            if value == self.m_value:
                return False
            self.m_value = value
            self.m_window.m_ask_arrange()
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> str:
        """Return the shown choice."""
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
