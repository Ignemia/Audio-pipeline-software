"""A frame whose contents can be longer than itself."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_scroll_bar import PageScrollBar
from tools.page_ui.page_surface import PageSurface
from tools.page_ui.page_widget import PageWidget


class PageScrollFrame(PageWidget):
    """What is put into it lies in a part that moves. The bar and that part are known to the
    pages under the names that customtkinter has for them.
    """

    LOOK: dict[str, Any] = {
        "width": 200, "height": 200, "corner_radius": 6, "border_width": 0,
        "fg_color": "gray17", "border_color": "gray28", "scrollbar_button_color": "gray41",
    }
    STEP: float = 20.0  # pixels for a notch of the wheel

    def __init__(self, parent: Any, **options: Any) -> None:
        """Build it with its bar."""
        try:
            super().__init__(parent, **options)
            self.m_parent_canvas: PageScrollFrame = self  # it has yview
            self.m_scrollbar: PageScrollBar = PageScrollBar(
                self, button_color=self.m_options["scrollbar_button_color"], command=self.m_yview)
            self.m_children.remove(self.m_scrollbar)
            self.m_scrollbar.m_grid()
            self.m_away: float = 0.0  # pixels that are above what is seen
            self.m_inside: PageSurface | None = None
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageScrollFrame: {exc}") from exc
        finally:
            pass

    def m_edge(self) -> int:
        """Return the room between the frame and its contents."""
        try:
            return self.m_px(self.m_options["corner_radius"] + self.m_options["border_width"])
        except Exception:
            raise
        finally:
            pass

    def m_need(self) -> tuple[float, float]:
        """Ask for the size that is set, not for that of the contents."""
        try:
            wide, high = self.m_natural()
            return (wide + self.m_edge() + self.m_px(self.m_scrollbar.m_options["width"]),
                    high + 2 * self.m_edge())
        except Exception:
            raise
        finally:
            pass

    def m_view(self) -> tuple[int, int, int, int]:
        """Return the part of the window in which the contents are seen."""
        try:
            left, top, wide, high = self.m_box
            edge, border = self.m_edge(), self.m_px(self.m_options["border_width"] + 1)
            bar = self.m_px(self.m_scrollbar.m_options["width"]) if self.m_scrollbar.m_way else 0
            return left + edge, top + edge, max(1, wide - edge - bar - border), max(
                1, high - 2 * edge)
        except Exception:
            raise
        finally:
            pass

    def m_long(self) -> float:
        """Return how high the contents are."""
        try:
            return super().m_need()[1] if self.m_children else 0.0
        except Exception:
            raise
        finally:
            pass

    def m_put_children(self, box: tuple[int, int, int, int], surface: PageSurface) -> bool:
        """Put the contents into the part of the box that is seen, moved by what is above it."""
        try:
            self.m_box = box
            view = self.m_view()
            long = max(self.m_long(), float(view[3]))
            self.m_away = max(0.0, min(self.m_away, long - view[3]))
            self.m_inside = self.m_inside or self.m_window.m_surface_new()
            self.m_inside.m_fit(self.m_cut(view, surface.m_box()))
            self.m_inside.m_show(True)
            moved = view[0], view[1] - round(self.m_away), view[2], round(long)
            super().m_put_children(moved, self.m_inside)
            self.m_scrollbar.m_set(self.m_away / long, (self.m_away + view[3]) / long)
            if self.m_scrollbar.m_way:
                self.m_scrollbar.m_put(
                    (view[0] + view[2], view[1], self.m_scrollbar.m_px(
                        self.m_scrollbar.m_options["width"]), view[3]), surface)
            else:
                self.m_scrollbar.m_hide()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the frame."""
        try:
            look = self.m_options
            return brush.m_frame(self.m_box[2:], self.m_px(look["corner_radius"]),
                                 self.m_px(look["border_width"]), self.m_ground(),
                                 look["border_color"])
        except Exception:
            raise
        finally:
            pass

    def m_yview(self, *move: Any) -> tuple[float, float]:
        """Return which part is seen; ("moveto", share) shows another one first."""
        try:
            view, long = self.m_view(), self.m_long()
            if move and move[0] == "moveto":
                self.m_away = float(move[1]) * long
                self.m_window.m_ask_arrange()
            if long <= view[3]:
                return 0.0, 1.0
            return self.m_away / long, min(1.0, (self.m_away + view[3]) / long)
        except Exception:
            raise
        finally:
            pass

    def m_reach(self, x: int, y: int) -> list[PageWidget]:
        """What is cut off cannot be under the mouse."""
        try:
            left, top, wide, high = self.m_view()
            inside = left <= x < left + wide and top <= y < top + high
            return super().m_reach(x, y) if inside else [self.m_scrollbar]
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """The wheel moves the contents."""
        try:
            if kind != "wheel" or self.m_long() <= self.m_view()[3]:
                return False
            self.m_away -= event.delta * self.STEP
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    def m_hide(self) -> bool:
        """The contents and the bar go with the frame."""
        try:
            if self.m_inside is not None:
                self.m_inside.m_show(False)
            self.m_scrollbar.m_hide()
            return super().m_hide()
        except Exception:
            raise
        finally:
            pass

    def m_renew(self) -> bool:
        """The window is made anew."""
        try:
            self.m_inside = None
            self.m_scrollbar.m_renew()
            return super().m_renew()
        except Exception:
            raise
        finally:
            pass
