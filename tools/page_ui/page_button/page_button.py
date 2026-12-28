"""A button."""

import math
from typing import Any

from tools.app_log import AppLog
from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_widget import PageWidget


class PageButton(PageWidget):
    """Calls its command when the mouse is released over it. It has another colour under the
    mouse, and shows its own again for a moment when it was pressed.
    """

    LOOK: dict[str, Any] = {
        "width": 140, "height": 28, "corner_radius": 6, "border_width": 0, "text": "",
        "fg_color": "#1F6AA5", "hover_color": "#144870", "border_color": "#949A9F",
        "text_color": "#DCE4EE", "text_color_disabled": "gray60", "state": "normal",
        "command": None,
    }
    ROOM: int = 2  # least room around the text
    BLINK_MS: float = 100.0

    def __init__(self, parent: Any, **options: Any) -> None:
        """Build it for a command."""
        try:
            super().__init__(parent, **options)
            self.m_blinks: bool = False
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageButton: {exc}") from exc
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Have room for the text between the round corners."""
        try:
            file, size = self.m_get_font()
            look, least = self.m_options, super().m_natural()
            side = max(look["corner_radius"], look["border_width"] + 1, self.ROOM)
            edge = max(look["border_width"] + 1, self.ROOM)
            text = math.ceil(self.m_window.m_fonts.m_wide(look["text"], file, size))
            wide = text + 2 * self.m_px(side) + self.ROOM
            return max(least[0], wide), max(least[1], PageFonts.s_Line(size) + 2 * self.m_px(edge))
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw it with the colour that it has now."""
        try:
            look, (wide, high) = self.m_options, self.m_box[2:]
            works = look["state"] == "normal"
            colour = look["hover_color"] if self.m_over and works and not self.m_blinks else (
                self.m_ground())
            brush.m_frame((wide, high), self.m_px(look["corner_radius"]),
                          self.m_px(look["border_width"]), colour, look["border_color"])
            file, size = self.m_get_font()
            text = str(look["text"])
            room = wide - brush.m_fonts.m_wide(text, file, size)
            brush.m_text(round(room / 2), (high - PageFonts.s_Line(size)) // 2, text,
                         look["text_color" if works else "text_color_disabled"], file, size)
            return works
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Change its colour, and do what it is for wherever it is pressed."""
        try:
            del event
            if kind in ("enter", "leave"):
                self.m_blinks = False
                return self.m_redraw()
            if kind != "release" or not self.m_over or self.m_options["state"] != "normal":
                return False
            self.m_blinks = self.m_redraw()
            self.m_after(self.BLINK_MS, self.m_calm)
            return bool(self.m_invoke())
        except Exception:
            raise
        finally:
            pass

    def m_calm(self) -> bool:
        """The moment is over."""
        try:
            self.m_blinks = False
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_invoke(self) -> Any:
        """Call the command as if it was pressed."""
        try:
            command = self.m_options["command"]
            if self.m_options["state"] != "normal" or command is None:
                return None
            AppLog.s_Debug("button pressed", text=str(self.m_options.get("text", "")))
            return command()
        except Exception:
            raise
        finally:
            pass

    def m_cursor(self) -> str:
        """Show a hand while it can be pressed."""
        try:
            return self.HAND if self.m_options["state"] == "normal" else ""
        except Exception:
            raise
        finally:
            pass
