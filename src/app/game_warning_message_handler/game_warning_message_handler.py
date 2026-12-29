"""Window procedure of the game-start warning: drawing, mouse, countdown and the choice."""

import ctypes
import math
import sys
import time
from ctypes import wintypes

from src.app.enums import GameWarningAction
from src.app.game_warning_constants import GameWarningConstants
from src.app.game_warning_painter import GameWarningPainter
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.win32 import WindowMessage


class GameWarningMessageHandler:
    """State of one open warning; lives on the window's thread and as long as the window."""

    FIRST_BUTTON_ID: int = 100
    WINDOW_PROCEDURE_INDEX: int = -4
    CLICK_WITHOUT_FOCUS: int = 3
    ARROW_CURSOR: int = 32512
    HAND_CURSOR: int = 32649

    def __init__(
        self, user: ctypes.CDLL, window: int, painter: GameWarningPainter, auto_dismiss_s: float
    ) -> None:
        """The countdown starts now; nothing is chosen yet."""
        try:
            self.__m_user: ctypes.CDLL = user
            self.__m_window: int = window
            self.__m_painter: GameWarningPainter = painter
            self.__m_ends_at: float = time.monotonic() + auto_dismiss_s
            self.__m_seconds_left: int = math.ceil(auto_dismiss_s)
            self.__m_hovered: GameWarningAction | None = None
            self.__m_choice: GameWarningAction | None = None
            self.__m_standard: object = None
            self.__m_procedure: object = None  # Windows calls it: it must stay alive
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningMessageHandler") from exc
        finally:
            pass

    def __m_declare_signatures(self) -> bool:
        """Tell ctypes which user32 calls take and return pointers."""
        try:
            user = self.__m_user
            number, pointer = ctypes.c_ssize_t, ctypes.c_void_p
            user.BeginPaint.restype = pointer
            user.LoadCursorW.restype = pointer
            user.GetWindowLongPtrW.restype = pointer
            user.SetWindowLongPtrW.argtypes = [pointer, ctypes.c_int, pointer]
            user.SetWindowLongPtrW.restype = pointer
            user.CallWindowProcW.argtypes = [
                pointer,
                pointer,
                ctypes.c_uint,
                ctypes.c_size_t,
                number,
            ]
            user.CallWindowProcW.restype = number
            return True
        except Exception as exc:
            raise RuntimeError(f"Warning window failed: {exc}") from exc
        finally:
            pass

    def m_attach(self) -> bool:
        """Route the window's messages here; keep this object as long as the window."""
        try:
            if sys.platform != "win32":
                return False
            self.__m_declare_signatures()
            number, pointer = ctypes.c_ssize_t, ctypes.c_void_p
            window = pointer(self.__m_window)
            kind = ctypes.WINFUNCTYPE(number, pointer, ctypes.c_uint, ctypes.c_size_t, number)
            user = self.__m_user
            self.__m_standard = user.GetWindowLongPtrW(window, self.WINDOW_PROCEDURE_INDEX)
            procedure = kind(self.m_handle)
            self.__m_procedure = procedure
            user.SetWindowLongPtrW(
                self.__m_window, self.WINDOW_PROCEDURE_INDEX, ctypes.cast(procedure, pointer)
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Warning window failed: {exc}") from exc
        finally:
            pass

    def m_get_choice(self) -> GameWarningAction | None:
        """Return the first button chosen; None when the window was only closed."""
        try:
            return self.__m_choice
        except Exception:
            return None
        finally:
            pass

    def m_choose(self, action: GameWarningAction | None) -> int:
        """Remember the first choice and close; a place beside the buttons does nothing."""
        try:
            if action is not None:
                if self.__m_choice is None:
                    self.__m_choice = action
                self.__m_user.DestroyWindow(ctypes.c_void_p(self.__m_window))
            return 0
        except Exception:
            return 0
        finally:
            pass

    def __m_find_command(self, button_id: int) -> GameWarningAction | None:
        """Return the action of a command a hotkey sent; None for an unknown id."""
        try:
            place = button_id - self.FIRST_BUTTON_ID
            if not 0 <= place < len(GameWarningConstants.BUTTONS):
                return None
            return GameWarningConstants.BUTTONS[place].m_action
        except Exception:
            return None
        finally:
            pass

    def __m_find_hovered(self) -> GameWarningAction | None:
        """The button under the mouse."""
        try:
            place = wintypes.POINT()
            self.__m_user.GetCursorPos(ctypes.byref(place))
            self.__m_user.ScreenToClient(ctypes.c_void_p(self.__m_window), ctypes.byref(place))
            return self.__m_painter.m_find_button(place.x, place.y)
        except Exception:
            return None
        finally:
            pass

    def m_refresh(self) -> int:
        """Count down and follow the mouse; redraw only when something changed."""
        try:
            seconds_left = math.ceil(self.__m_ends_at - time.monotonic())
            if seconds_left <= 0:
                return self.m_choose(GameWarningAction.DISMISS)
            hovered = self.__m_find_hovered()
            if (seconds_left, hovered) != (self.__m_seconds_left, self.__m_hovered):
                self.__m_seconds_left, self.__m_hovered = seconds_left, hovered
                self.__m_user.InvalidateRect(ctypes.c_void_p(self.__m_window), None, 0)
            return 0
        except Exception:
            return 0
        finally:
            pass

    def __m_paint(self, target: int) -> int:
        """Draw the window as it stands; one that cannot be drawn is closed, not left empty."""
        try:
            user, pointer = self.__m_user, ctypes.c_void_p
            area = (ctypes.c_uint64 * 10)()  # larger than PAINTSTRUCT (72 bytes)
            device = user.BeginPaint(pointer(target), area)
            is_drawn = self.__m_painter.m_paint(device, self.__m_seconds_left, self.__m_hovered)
            user.EndPaint(pointer(target), area)
            if not is_drawn:
                message = "The game warning was closed because it could not be drawn"
                RuntimeLog.s_Error(message, RuntimeEventCategory.LIFECYCLE)
                user.DestroyWindow(pointer(target))
            return 0
        except Exception:
            return 0
        finally:
            pass

    def __m_set_cursor(self) -> int:
        """Show a hand over a button, an arrow elsewhere."""
        try:
            self.m_refresh()
            shape = self.ARROW_CURSOR if self.__m_hovered is None else self.HAND_CURSOR
            user, pointer = self.__m_user, ctypes.c_void_p
            user.SetCursor(pointer(user.LoadCursorW(None, pointer(shape))))
            return 1
        except Exception:
            return 0
        finally:
            pass

    def m_handle(self, target: int, message: int, value: int, extra: int) -> int:
        """Drawing, mouse, countdown and closing; the rest is standard behaviour."""
        try:
            if message == WindowMessage.PAINT:
                return self.__m_paint(target)
            if message == WindowMessage.ERASE_BACKGROUND:
                return 1
            if message == WindowMessage.TIMER:
                return self.m_refresh()
            if message == WindowMessage.SET_CURSOR:
                return self.__m_set_cursor()
            if message == WindowMessage.MOUSE_ACTIVATE:
                return self.CLICK_WITHOUT_FOCUS
            if message == WindowMessage.MOUSE_UP:
                x, y = extra & 0xFFFF, extra >> 16 & 0xFFFF
                return self.m_choose(self.__m_painter.m_find_button(x, y))
            if message == WindowMessage.COMMAND:
                return self.m_choose(self.__m_find_command(value & 0xFFFF))
            user, pointer = self.__m_user, ctypes.c_void_p
            if message == WindowMessage.CLOSE:
                user.DestroyWindow(pointer(target))
                return 0
            if message == WindowMessage.DESTROY:
                user.PostQuitMessage(0)
                return 0
            return int(user.CallWindowProcW(self.__m_standard, target, message, value, extra))
        except Exception:
            return 0
        finally:
            pass
