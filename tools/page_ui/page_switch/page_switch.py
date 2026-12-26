"""A switch with words beside it."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_widget import PageWidget


class PageSwitch(PageWidget):
    """A press anywhere on it turns it on or off."""

    LOOK: dict[str, Any] = {
        "width": 100, "height": 24, "switch_width": 36, "switch_height": 18, "border_width": 3,
        "fg_color": "#4A4D50", "progress_color": "#1F6AA5", "button_color": "#D5D9DE",
        "button_hover_color": "gray100", "text_color": "#DCE4EE", "text": "", "command": None,
        "state": "normal",
    }
    GAP: int = 6

    def __init__(self, parent: Any, **options: Any) -> None:
        """It is off at first."""
        try:
            super().__init__(parent, **options)
            self.m_on: bool = False
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageSwitch: {exc}") from exc
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Have room for the switch and its words."""
        try:
            file, size = self.m_get_font()
            look, least = self.m_options, super().m_natural()
            wide = self.m_window.m_fonts.m_wide(look["text"], file, size)
            return (max(least[0], self.m_px(look["switch_width"]) + self.m_px(self.GAP) + wide),
                    max(least[1], PageFonts.s_Line(size)))
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the track, the knob at one of its ends, and the words."""
        try:
            look, (_, high) = self.m_options, self.m_box[2:]
            wide, knob = self.m_px(look["switch_width"]), self.m_px(look["switch_height"])
            border, top = self.m_px(look["border_width"]), (high - knob) // 2
            track = look["progress_color"] if self.m_on else look["fg_color"]
            brush.m_box(border, top + border, wide - 2 * border, knob - 2 * border, track, knob)
            colour = look["button_hover_color" if self.m_over else "button_color"]
            brush.m_box(wide - knob if self.m_on else 0, top, knob, knob, colour, knob)
            file, size = self.m_get_font()
            brush.m_text(wide + self.m_px(self.GAP), (high - PageFonts.s_Line(size)) // 2,
                         look["text"], look["text_color"], file, size)
            return self.m_on
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Follow the mouse; it does not matter where on it that is."""
        try:
            del event
            if kind in ("enter", "leave"):
                return self.m_redraw()
            return kind == "press" and self.m_toggle()
        except Exception:
            raise
        finally:
            pass

    def m_toggle(self) -> bool:
        """Turn it and call the command."""
        try:
            if self.m_options["state"] != "normal":
                return False
            self.m_on = not self.m_on
            self.m_redraw()
            if self.m_options["command"] is not None:
                self.m_options["command"]()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_select(self) -> bool:
        """Turn it on without calling the command."""
        try:
            if self.m_on:
                return False
            self.m_on = True
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_deselect(self) -> bool:
        """Turn it off without calling the command."""
        try:
            if not self.m_on:
                return False
            self.m_on = False
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> int:
        """Return 1 while it is on, else 0."""
        try:
            return int(self.m_on)
        except Exception:
            raise
        finally:
            pass

    def m_cursor(self) -> str:
        """Show a hand while it can be turned."""
        try:
            return self.HAND if self.m_options["state"] == "normal" else ""
        except Exception:
            raise
        finally:
            pass
