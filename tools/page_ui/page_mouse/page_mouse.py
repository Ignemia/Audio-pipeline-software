"""Finds out which part of a page the mouse is for."""

import ctypes
from typing import Any

from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_menu import PageMenu
from tools.page_ui.page_widget import PageWidget


class PageMouse:
    """While a button is held, everything goes to the part that it was pressed on."""

    NAMES: tuple[int, ...] = (1, 3, 2)  # tkinter's numbers for left, right and middle
    SHIFT: int = 0x10
    DOWN: int = 0x8000
    HAND: int = 32649  # Windows' pointers
    ARROW: int = 32512

    def __init__(self, window: Any) -> None:
        """Serve a PageWindow."""
        try:
            self.__m_window: Any = window
            self.m_place: tuple[int, int] = (-1, -1)
            self.m_over: PageWidget | None = None
            self.m_held: PageWidget | None = None
            self.m_button: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageMouse: {exc}") from exc
        finally:
            pass

    def m_find(self, part: PageWidget) -> PageWidget:
        """Return the innermost part under the mouse."""
        try:
            x, y = self.m_place
            for child in part.m_reach(x, y):
                left, top, wide, high = child.m_box
                if child.m_seen and left <= x < left + wide and top <= y < top + high:
                    return self.m_find(child)
            return part
        except Exception:
            raise
        finally:
            pass

    def m_event(self, part: PageWidget, delta: int = 0) -> PageEvent:
        """Return the place of the mouse as a part of a page sees it."""
        try:
            shift = ctypes.WinDLL("user32").GetKeyState(self.SHIFT) & self.DOWN
            x, y = (at - edge for at, edge in zip(self.m_place, part.m_box[:2], strict=True))
            return PageEvent(part, x, y, state=int(bool(shift)), delta=delta)
        except Exception:
            raise
        finally:
            pass

    def m_enter(self, now: PageWidget | None) -> bool:
        """Tell the parts that the mouse left and came to."""
        try:
            if now is self.m_over:
                return False
            before, self.m_over = self.m_over, now
            for part, inside in ((before, False), (now, True)):
                if part is not None and part.m_alive:
                    event, part.m_over = self.m_event(part), inside
                    part.m_mouse("enter" if inside else "leave", event)
                    self.__m_window.m_tell(part, "<Enter>" if inside else "<Leave>", event)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_move(self, x: int, y: int) -> bool:
        """The mouse may be somewhere else, or something else may lie under it now."""
        try:
            moved, self.m_place = (x, y) != self.m_place, (x, y)
            window = self.__m_window
            menu: PageMenu | None = window.m_menu
            if menu is not None:
                at = menu.m_find(x, y)
                if at != menu.m_at:
                    menu.m_at = at
                    window.m_paint_menu()
                self.m_enter(None)
                return moved
            inside = 0 <= x < window.m_box[2] and 0 <= y < window.m_box[3]
            found = self.m_find(window) if inside else None
            if self.m_held is not None:
                self.m_enter(found if found is self.m_held else None)
            else:
                self.m_enter(found)
            part = self.m_held or found
            if moved and part is not None:
                event = self.m_event(part)
                part.m_mouse("drag" if self.m_held and self.m_button == 1 else "move", event)
                held = f"<B{self.m_button}-Motion>"
                window.m_tell(part, held if self.m_held and held in part.m_binds else "<Motion>",
                              event)
            return moved
        except Exception:
            raise
        finally:
            pass

    def m_press(self, button: int) -> bool:
        """A button went down."""
        try:
            window, number = self.__m_window, self.NAMES[button]
            if window.m_menu is not None:
                menu, at = window.m_menu, window.m_menu.m_find(*self.m_place)
                window.m_open_menu(None)
                return at >= 0 and bool(menu.m_choose(at))
            part = self.m_over
            if part is None or self.m_held is not None:
                return False
            self.m_held, self.m_button = part, number
            event = self.m_event(part)
            if number == 1:
                part.m_mouse("press", event)
            return bool(window.m_tell(part, f"<Button-{number}>", event))
        except Exception:
            raise
        finally:
            pass

    def m_release(self, button: int) -> bool:
        """A button went up."""
        try:
            part, number = self.m_held, self.NAMES[button]
            if part is None or number != self.m_button:
                return False
            self.m_held = None
            event = self.m_event(part)
            if number == 1 and part.m_alive:
                part.m_mouse("release", event)
            self.__m_window.m_tell(part, f"<ButtonRelease-{number}>", event)
            return self.m_move(*self.m_place)
        except Exception:
            raise
        finally:
            pass

    def m_wheel(self, notches: int) -> bool:
        """The wheel was turned: the innermost part that has a use for it takes it."""
        try:
            part = self.m_over
            while part is not None:
                if part.m_mouse("wheel", self.m_event(part, notches)):
                    return True
                part = None if part.m_parent is part else part.m_parent
            return False
        except Exception:
            raise
        finally:
            pass

    def m_answer(self) -> int:
        """Return which of Windows' pointers belongs here."""
        try:
            part = self.m_held or self.m_over
            hand = self.__m_window.m_menu is not None or (
                part is not None and part.m_cursor() == PageWidget.HAND)
            return self.HAND if hand else self.ARROW
        except Exception:
            raise
        finally:
            pass
