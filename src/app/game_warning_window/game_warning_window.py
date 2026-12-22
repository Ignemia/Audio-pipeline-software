"""The game-start warning: a native window that never takes the keyboard from the game."""

import ctypes
import math
import sys
import threading
import time
from collections.abc import Callable

from src.app.enums import GameWarningAction
from src.app.game_warning_constants import GameWarningConstants as C
from src.app.game_warning_painter import GameWarningPainter
from src.app.global_hotkey_listener import GlobalHotkeyListener
from src.dsp_core import ServiceResult, StatusCode


class GameWarningWindow:
    """One warning at a time, on a thread of its own; it dismisses itself after 30 s.

    Not tkinter: Tk activates its first window, which minimizes full-screen games, and ends the
    whole process when its objects are freed by another thread.
    """

    THREAD_NAME: str = "game-warning-window"
    READY_TIMEOUT_S: float = 2.0
    CLASS_NAME: str = "#32770"  # the plain dialog window that Windows provides
    EX_STYLE: int = 0x08000088  # never activated, always on top, not in Alt+Tab
    STYLE: int = 0x80000000  # popup without a frame
    SHOW_WITHOUT_FOCUS: int = 4
    KEEP_ORDER_AND_FOCUS: int = 0x0014
    WINDOW_PROCEDURE_INDEX: int = -4
    MESSAGE_DESTROY: int = 0x0002
    MESSAGE_PAINT: int = 0x000F
    MESSAGE_CLOSE: int = 0x0010
    MESSAGE_ERASE: int = 0x0014
    MESSAGE_SET_CURSOR: int = 0x0020
    MESSAGE_MOUSE_ACTIVATE: int = 0x0021
    MESSAGE_COMMAND: int = 0x0111
    MESSAGE_TIMER: int = 0x0113
    MESSAGE_MOUSE_UP: int = 0x0202
    CLICK_WITHOUT_FOCUS: int = 3
    ARROW_CURSOR: int = 32512
    HAND_CURSOR: int = 32649
    CORNER_ATTRIBUTE: int = 33
    BORDER_ATTRIBUTE: int = 34
    ROUND_CORNERS: int = 2
    BORDER_COLOR: int = 0x00644B40  # --border-hover as 0x00BBGGRR
    SHARP_ON_EVERY_MONITOR: int = -4
    TIMER_MS: int = 100
    FIRST_BUTTON_ID: int = 100
    MARGIN_PX: int = 16

    def __init__(self, auto_dismiss_s: float = C.AUTO_DISMISS_S) -> None:
        """Nothing is shown yet."""
        try:
            self.__m_auto_dismiss_s: float = auto_dismiss_s
            self.__m_window: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningWindow") from exc
        finally:
            pass

    def m_show(
        self, message: str, on_action: Callable[[GameWarningAction], bool]
    ) -> ServiceResult[bool]:
        """Open the window; on_action runs after a button, a hotkey or the countdown."""
        try:
            if sys.platform != "win32":
                return ServiceResult.s_Err("The warning needs Windows", StatusCode.ERROR)
            self.m_close()
            ready = threading.Event()
            threading.Thread(
                target=self.__m_run,
                args=(message, on_action, ready),
                name=self.THREAD_NAME,
                daemon=True,
            ).start()
            if not ready.wait(self.READY_TIMEOUT_S) or not self.__m_window:
                return ServiceResult.s_Err("The warning did not open", StatusCode.ERROR)
            return ServiceResult.s_Ok(True, "Warning shown")
        except Exception as exc:
            return ServiceResult.s_Err(f"Warning window failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_close(self) -> bool:
        """Close the window without an action."""
        try:
            window = self.__m_window
            self.__m_window = 0
            return bool(window) and self.__m_post(window, self.MESSAGE_CLOSE, 0)
        except Exception:
            return False
        finally:
            pass

    def __m_post(self, window: int, message: int, value: int) -> bool:
        """Send a message to the window's thread."""
        try:
            if sys.platform != "win32":
                return False
            post = ctypes.WinDLL("user32").PostMessageW
            return bool(post(ctypes.c_void_p(window), message, value, 0))
        except Exception:
            return False
        finally:
            pass

    def __m_run(
        self, message: str, on_action: Callable[[GameWarningAction], bool], ready: threading.Event
    ) -> bool:
        """Thread body: show, handle messages until closed, then carry out the choice."""
        if sys.platform != "win32":
            return False
        painter: GameWarningPainter | None = None
        hotkeys: GlobalHotkeyListener | None = None
        choice: list[GameWarningAction] = []
        try:
            user = ctypes.WinDLL("user32")
            window, painter = self.__m_build(user, message)
            handler = self.__m_attach(user, window, painter, choice)
            hotkeys = GlobalHotkeyListener(
                C.HOTKEY_MODIFIERS,
                {
                    key: self.__m_make_command(window, index)
                    for index, (_, _, _, key) in enumerate(C.BUTTONS)
                },
            )
            hotkeys.m_start()
            user.SetTimer(ctypes.c_void_p(window), 1, self.TIMER_MS, None)
            user.ShowWindow(ctypes.c_void_p(window), self.SHOW_WITHOUT_FOCUS)
            self.__m_window = window
            ready.set()
            received = (ctypes.c_uint64 * 8)()  # larger than MSG (48 bytes)
            while handler and user.GetMessageW(ctypes.byref(received), None, 0, 0) > 0:
                user.DispatchMessageW(ctypes.byref(received))
            if self.__m_window == window:
                self.__m_window = 0
            return on_action(choice[0]) if choice else True
        except Exception:
            return False
        finally:
            ready.set()
            if hotkeys is not None:
                hotkeys.m_stop()
            if painter is not None:
                painter.m_close()

    def __m_make_command(self, window: int, index: int) -> Callable[[], bool]:
        """A hotkey does what a click on its button does."""
        try:
            button = self.FIRST_BUTTON_ID + index
            return lambda: self.__m_post(window, self.MESSAGE_COMMAND, button)
        except Exception as exc:
            raise RuntimeError(f"Warning hotkey failed: {exc}") from exc
        finally:
            pass

    def __m_build(self, user: ctypes.CDLL, message: str) -> tuple[int, GameWarningPainter]:
        """Create the hidden window in the top right corner, sharp at any screen scaling."""
        try:
            pointer = ctypes.c_void_p
            user.SetThreadDpiAwarenessContext(pointer(self.SHARP_ON_EVERY_MONITOR))
            user.CreateWindowExW.restype = pointer
            place = (0, 0, 1, 1)
            window = user.CreateWindowExW(
                self.EX_STYLE, self.CLASS_NAME, C.TITLE, self.STYLE, *place, None, None, None, None
            )
            if not window:
                raise RuntimeError("Windows refused the window")
            painter = GameWarningPainter(user.GetDpiForWindow(pointer(window)) / 96.0, message)
            width, height = painter.m_get_size()
            left = max(0, user.GetSystemMetrics(0) - width - self.MARGIN_PX)
            user.SetWindowPos(
                pointer(window),
                None,
                left,
                self.MARGIN_PX,
                width,
                height,
                self.KEEP_ORDER_AND_FOCUS,
            )
            look = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute  # ignored before Windows 11
            for attribute, value in (
                (self.CORNER_ATTRIBUTE, self.ROUND_CORNERS),
                (self.BORDER_ATTRIBUTE, self.BORDER_COLOR),
            ):
                look(pointer(window), attribute, ctypes.byref(ctypes.c_int(value)), 4)
            return int(window), painter
        except Exception as exc:
            raise RuntimeError(f"Warning window failed: {exc}") from exc
        finally:
            pass

    def __m_find_hovered(
        self, user: ctypes.CDLL, window: int, painter: GameWarningPainter
    ) -> int | None:
        """The button under the mouse."""
        try:
            place = (ctypes.c_long * 2)()
            user.GetCursorPos(place)
            user.ScreenToClient(ctypes.c_void_p(window), place)
            return painter.m_find_button(place[0], place[1])
        except Exception:
            return None
        finally:
            pass

    def __m_attach(
        self,
        user: ctypes.CDLL,
        window: int,
        painter: GameWarningPainter,
        choice: list[GameWarningAction],
    ) -> object:
        """Route the window's messages here; the result must stay alive as long as the window."""
        try:
            number, pointer = ctypes.c_ssize_t, ctypes.c_void_p
            kind = ctypes.WINFUNCTYPE(number, pointer, ctypes.c_uint, ctypes.c_size_t, number)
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
            standard = user.GetWindowLongPtrW(pointer(window), self.WINDOW_PROCEDURE_INDEX)
            ends_at = time.monotonic() + self.__m_auto_dismiss_s
            shown: list[tuple[int, int | None]] = [(math.ceil(self.__m_auto_dismiss_s), None)]

            def Choose(index: int | None) -> int:
                """Remember the first choice and close."""
                # TRY return 0
                if index is not None and 0 <= index < len(C.BUTTONS):
                    if not choice:
                        choice.append(C.BUTTONS[index][0])
                    user.DestroyWindow(pointer(window))
                return 0
        except Exception as exc:
            raise RuntimeError(f"Warning window failed: {exc}") from exc
        finally:
            pass

        def Refresh() -> int:
            """Count down and follow the mouse; redraw only when something changed."""
            try:
                left = math.ceil(ends_at - time.monotonic())
                if left <= 0:
                    return Choose(0)
                state = (left, self.__m_find_hovered(user, window, painter))
                if state != shown[0]:
                    shown[0] = state
                    user.InvalidateRect(pointer(window), None, 0)
                return 0
            except Exception:
                return 0
            finally:
                pass

        def Handle(target: int, message: int, value: int, extra: int) -> int:
            """Drawing, mouse, countdown and closing; the rest is standard behaviour."""
            try:
                if message == self.MESSAGE_PAINT:
                    area = (ctypes.c_uint64 * 10)()  # larger than PAINTSTRUCT (72 bytes)
                    painter.m_paint(user.BeginPaint(pointer(target), area), *shown[0])
                    user.EndPaint(pointer(target), area)
                    return 0
                if message == self.MESSAGE_ERASE:
                    return 1
                if message == self.MESSAGE_TIMER:
                    return Refresh()
                if message == self.MESSAGE_SET_CURSOR:
                    Refresh()
                    shape = self.ARROW_CURSOR if shown[0][1] is None else self.HAND_CURSOR
                    user.SetCursor(pointer(user.LoadCursorW(None, pointer(shape))))
                    return 1
                if message == self.MESSAGE_MOUSE_ACTIVATE:
                    return self.CLICK_WITHOUT_FOCUS
                if message == self.MESSAGE_MOUSE_UP:
                    return Choose(painter.m_find_button(extra & 0xFFFF, extra >> 16 & 0xFFFF))
                if message == self.MESSAGE_COMMAND:
                    return Choose((value & 0xFFFF) - self.FIRST_BUTTON_ID)
                if message == self.MESSAGE_CLOSE:
                    user.DestroyWindow(pointer(target))
                    return 0
                if message == self.MESSAGE_DESTROY:
                    user.PostQuitMessage(0)
                    return 0
                return int(user.CallWindowProcW(standard, target, message, value, extra))
            except Exception:
                return 0
            finally:
                pass

        handler = kind(Handle)
        user.SetWindowLongPtrW(window, self.WINDOW_PROCEDURE_INDEX, ctypes.cast(handler, pointer))
        return handler
        # END
