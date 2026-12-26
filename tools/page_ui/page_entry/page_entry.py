"""A field to type in."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_surface import PageSurface
from tools.page_ui.page_widget import PageWidget


class PageEntry(PageWidget):
    """The frame is drawn here; the text is a field of Dear PyGui, which knows how to type."""

    LOOK: dict[str, Any] = {
        "width": 140, "height": 28, "corner_radius": 6, "border_width": 2, "fg_color": "#343638",
        "border_color": "#565B5E", "text_color": "#DCE4EE", "justify": "left", "state": "normal",
    }
    AGAIN: int = 3  # pictures in which a text is written again after somebody typed

    def __init__(self, parent: Any, **options: Any) -> None:
        """It is empty at first."""
        try:
            super().__init__(parent, **options)
            self.m_text: str = ""
            self.m_item: int | str = 0
            self.m_active: bool = False
            self.__m_left: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageEntry: {exc}") from exc
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Have room for a line between the edges."""
        try:
            _, size = self.m_get_font()
            wide, high = super().m_natural()
            return wide, max(high, PageFonts.s_Line(size) + 2 * self.m_px(
                self.m_options["border_width"]))
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the frame and put the field into it."""
        try:
            look = self.m_options
            brush.m_frame(self.m_box[2:], self.m_px(look["corner_radius"]),
                          self.m_px(look["border_width"]), look["fg_color"], look["border_color"])
            return self.m_place_text()
        except Exception:
            raise
        finally:
            pass

    def m_place_text(self) -> bool:
        """Put the field where the text belongs; it has a width of its own, so it can be moved."""
        try:
            ui, look = self.m_window.m_library, self.m_options
            file, size = self.m_get_font()
            line, side = PageFonts.s_Load(size, file), self.m_px(look["corner_radius"])
            left, top, wide, high = self.m_box
            room = max(1, wide - 2 * side)
            text = self.m_window.m_fonts.m_wide(self.m_text, file, size)
            free = max(0.0, room - text - 1)
            away = {"center": free / 2, "right": free}.get(look["justify"], 0.0)
            if not self.m_item:
                self.m_item = ui.add_input_text(
                    parent=self.m_window.m_fields, default_value=self.m_text, no_undo_redo=True)
            ui.configure_item(self.m_item, pos=(left + side, top + int(high - line) // 2),
                              width=room, show=self.m_seen, enabled=look["state"] == "normal")
            ui.bind_item_font(self.m_item, self.m_window.m_fonts.m_font(file, line))
            ui.bind_item_theme(self.m_item, self.m_window.m_field_look(
                look["text_color"], round(away)))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_write(self) -> bool:
        """Show the text of the page in the field."""
        try:
            if self.m_item:
                self.m_window.m_library.set_value(self.m_item, self.m_text)
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_look(self) -> bool:
        """Before every picture: see whether somebody types. Returns whether that changed."""
        try:
            if not self.m_item or not self.m_seen:
                return False
            ui = self.m_window.m_library
            active = bool(ui.is_item_active(self.m_item))
            if active != self.m_active:
                if not active:
                    self.m_read()
                self.m_active = active
                self.m_window.m_type_in(self if active else None)
                return True
            if active and self.m_read():
                return True
            if self.__m_left:
                self.__m_left -= 1
                ui.set_value(self.m_item, self.m_text)
                return True
            return False
        except Exception:
            raise
        finally:
            pass

    def m_read(self) -> bool:
        """Take over what was typed; returns whether that is new."""
        try:
            if self.__m_left or not self.m_active:
                return False
            text = str(self.m_window.m_library.get_value(self.m_item))
            if text == self.m_text:
                return False
            self.m_text = text
            self.m_redraw()
            self.m_window.m_tell(self, "<KeyRelease>", PageEvent(self))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_enter(self) -> bool:
        """The return key was pressed; Dear PyGui ends the typing with it."""
        try:
            self.m_read()
            self.__m_left = self.AGAIN
            return bool(self.m_window.m_tell(self, "<Return>", PageEvent(self)))
        except Exception:
            raise
        finally:
            pass

    def m_leave(self) -> bool:
        """The keyboard went elsewhere: from now on only the page changes the text."""
        try:
            self.m_read()
            self.__m_left = self.AGAIN
            return True
        except Exception:
            raise
        finally:
            pass

    def m_put(self, box: tuple[int, int, int, int], surface: PageSurface) -> bool:
        """The field follows its frame."""
        try:
            shown = self.m_seen
            super().m_put(box, surface)
            return shown or self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_hide(self) -> bool:
        """The field goes with its frame."""
        try:
            if self.m_item:
                self.m_window.m_library.configure_item(self.m_item, show=False)
            return super().m_hide()
        except Exception:
            raise
        finally:
            pass

    def m_renew(self) -> bool:
        """The window is made anew."""
        try:
            self.m_item, self.m_active = 0, False
            return super().m_renew()
        except Exception:
            raise
        finally:
            pass

    def m_destroy(self) -> bool:
        """Take the field away too."""
        try:
            if self.m_item:
                self.m_window.m_library.delete_item(self.m_item)
            self.m_item = 0
            return super().m_destroy()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> str:
        """Return the text."""
        try:
            return self.m_text
        except Exception:
            raise
        finally:
            pass

    def m_insert(self, place: Any, text: str) -> bool:
        """Put more text in, at a place or at the "end"."""
        try:
            at = len(self.m_text) if place == "end" else int(place)
            self.m_text = self.m_text[:at] + text + self.m_text[at:]
            return self.m_write()
        except Exception:
            raise
        finally:
            pass

    def m_delete(self, first: Any, last: Any = None) -> bool:
        """Take text away."""
        try:
            start = int(first)
            end = start + 1 if last is None else len(self.m_text) if last == "end" else int(last)
            self.m_text = self.m_text[:start] + self.m_text[end:]
            return self.m_write()
        except Exception:
            raise
        finally:
            pass

    def m_xview_moveto(self, share: float) -> bool:
        """Nothing to do: a field that is left shows its beginning by itself."""
        try:
            return share == 0.0
        except Exception:
            raise
        finally:
            pass
