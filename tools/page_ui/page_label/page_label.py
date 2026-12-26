"""Text on a page."""

import math
from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_widget import PageWidget


class PageLabel(PageWidget):
    """Lines break at wraplength and where the text says so."""

    LOOK: dict[str, Any] = {
        "width": 0, "height": 28, "text": "", "text_color": "#DCE4EE", "anchor": "center",
        "justify": "center", "wraplength": 0, "fg_color": "transparent",
    }

    def m_lines(self) -> tuple[list[str], str, float]:
        """Return the lines with the file and the size of their font."""
        try:
            file, size = self.m_get_font()
            room = float(self.m_px(self.m_options["wraplength"] or 0))
            return (self.m_window.m_fonts.m_wrap(str(self.m_options["text"]), file, size, room),
                    file, size)
        except Exception:
            raise
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Have room for all lines."""
        try:
            lines, file, size = self.m_lines()
            wide = max(self.m_window.m_fonts.m_wide(line, file, size) for line in lines)
            least = super().m_natural()
            return max(least[0], float(math.ceil(wide))), max(
                least[1], float(len(lines) * PageFonts.s_Line(size)))
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Write the lines where anchor and justify want them."""
        try:
            lines, file, size = self.m_lines()
            widths = [brush.m_fonts.m_wide(line, file, size) for line in lines]
            high, whole = PageFonts.s_Line(size), max(widths)
            anchor, justify = self.m_options["anchor"], self.m_options["justify"]
            room = self.m_box[2] - whole
            left = room / 2 if anchor == "center" else room if "e" in anchor else 0.0
            if room < 0:  # as in tkinter, only what fits is seen
                left, lines = 0.0, [brush.m_fonts.m_cut(line, file, size, self.m_box[2])
                                    for line in lines]
            top = (self.m_box[3] - high * len(lines)) // 2
            if self.m_options["fg_color"] != "transparent":
                brush.m_box(0, 0, *self.m_box[2:], self.m_options["fg_color"])
            for place, (line, wide) in enumerate(zip(lines, widths, strict=True)):
                away = {"left": 0.0, "right": whole - wide}.get(justify, (whole - wide) / 2)
                brush.m_text(round(left + away), top + place * high, line,
                             self.m_options["text_color"], file, size)
            return bool(lines)
        except Exception:
            raise
        finally:
            pass
