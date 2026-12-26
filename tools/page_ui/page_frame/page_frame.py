"""A part of a page with others inside."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_widget import PageWidget


class PageFrame(PageWidget):
    """Can have a colour, an edge and round corners."""

    LOOK: dict[str, Any] = {
        "width": 200, "height": 200, "corner_radius": 6, "border_width": 0,
        "fg_color": "gray17", "border_color": "gray28",
    }

    def m_draw(self, brush: PageBrush) -> bool:
        """Fill it; without a colour only an edge is seen."""
        try:
            look, colour = self.m_options, self.m_options["fg_color"]
            border = self.m_px(look["border_width"])
            if colour == "transparent" and not border:
                return False
            return brush.m_frame(self.m_box[2:], self.m_px(look["corner_radius"]), border,
                                 self.m_ground(), look["border_color"])
        except Exception:
            raise
        finally:
            pass
