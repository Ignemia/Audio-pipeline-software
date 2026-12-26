"""A bar that shows which part of a long list is seen."""

from collections.abc import Callable
from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_widget import PageWidget


class PageScrollBar(PageWidget):
    """Calls its command with ("moveto", share), as tkinter's lists expect it."""

    LOOK: dict[str, Any] = {
        "width": 16, "height": 200, "button_color": "gray41", "button_hover_color": "gray53",
        "command": None,
    }
    SPACE: int = 4  # around the bar
    LEAST: int = 20  # its shortest length

    def __init__(self, parent: Any, **options: Any) -> None:
        """All is seen at first."""
        try:
            super().__init__(parent, **options)
            self.m_seen_part: tuple[float, float] = (0.0, 1.0)
            self.m_held: float = 0.0  # from the middle of the bar to the mouse
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageScrollBar: {exc}") from exc
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the bar."""
        try:
            space, (wide, high) = self.m_px(self.SPACE), self.m_box[2:]
            first, last = self.m_seen_part
            room, least = high - 2 * space, self.m_px(self.LEAST)
            length = max(least, (last - first) * room)
            away = first / max(1e-9, 1.0 - (last - first)) * (room - length)
            colour = self.m_options["button_hover_color" if self.m_over else "button_color"]
            return brush.m_box(space, space + away, wide - 2 * space, length, colour, wide)
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Move with the mouse."""
        try:
            if kind in ("enter", "leave"):
                return self.m_redraw()
            if kind not in ("press", "drag"):
                return False
            space, (first, last) = self.m_px(self.SPACE), self.m_seen_part
            share = (event.y - space) / max(1, self.m_box[3] - 2 * space)
            half = (last - first) / 2
            if kind == "press":
                self.m_held = first + half - share if first <= share <= last else 0.0
            middle = max(half, min(share + self.m_held, 1.0 - half))
            command: Callable[..., Any] | None = self.m_options["command"]
            if command is not None:
                command("moveto", middle - half)
            return self.m_set(middle - half, middle + half)
        except Exception:
            raise
        finally:
            pass

    def m_set(self, first: Any, last: Any) -> bool:
        """Show which part is seen, from 0 to 1."""
        try:
            part = float(first), float(last)
            if part == self.m_seen_part:
                return False
            self.m_seen_part = part
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> tuple[float, float]:
        """Return which part is seen."""
        try:
            return self.m_seen_part
        except Exception:
            raise
        finally:
            pass
