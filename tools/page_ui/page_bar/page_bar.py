"""How far something is."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_widget import PageWidget


class PageBar(PageWidget):
    """A thin bar that fills from the left."""

    LOOK: dict[str, Any] = {
        "width": 200, "height": 8, "fg_color": "#4A4D50", "progress_color": "#1F6AA5",
    }

    def __init__(self, parent: Any, **options: Any) -> None:
        """It is half full at first, as in customtkinter."""
        try:
            super().__init__(parent, **options)
            self.m_value: float = 0.5
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageBar: {exc}") from exc
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw both parts; an empty one still shows a dot."""
        try:
            look, (wide, high) = self.m_options, self.m_box[2:]
            brush.m_box(0, 0, wide, high, look["fg_color"], high)
            colour = look["progress_color"] or look["fg_color"]
            return brush.m_box(0, 0, high + self.m_value * (wide - high), high, colour, high)
        except Exception:
            raise
        finally:
            pass

    def m_set(self, value: float) -> bool:
        """Show a share from 0 to 1."""
        try:
            value = min(1.0, max(0.0, float(value)))
            if value == self.m_value:
                return False
            self.m_value = value
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> float:
        """Return the share."""
        try:
            return self.m_value
        except Exception:
            raise
        finally:
            pass
