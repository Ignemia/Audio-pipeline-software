"""The game-start warning: a native window that never takes the keyboard from the game."""

import ctypes
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes

from src.app.enums import GameWarningAction
from src.app.game_warning_button import GameWarningButton
from src.app.game_warning_constants import GameWarningConstants
from src.app.game_warning_message_handler import GameWarningMessageHandler
from src.app.game_warning_painter import GameWarningPainter
from src.app.game_warning_theme_constants import GameWarningThemeConstants
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.win32 import GlobalHotkeyListener, WindowMessage


class GameWarningWindow:
    """One warning at a time, on a thread of its own; it dismisses itself after AUTO_DISMISS_S.

    Not tkinter: Tk activates its first window, which minimizes full-screen games, and ends the
    whole process when its objects are freed by another thread.
    """

    CLASS_NAME: str = "#32770"  # the plain dialog window that Windows provides
    EX_STYLE: int = 0x08000088  # never activated, always on top, not in Alt+Tab
    STYLE: int = 0x80000000  # popup without a frame
    SHOW_WITHOUT_FOCUS: int = 4
    KEEP_ORDER_AND_FOCUS: int = 0x0014
    CORNER_ATTRIBUTE: int = 33
    BORDER_ATTRIBUTE: int = 34
    ROUND_CORNERS: int = 2
    SHARP_ON_EVERY_MONITOR: int = -4

    def __init__(self, auto_dismiss_s: float = GameWarningConstants.AUTO_DISMISS_S) -> None:
        """Nothing is shown yet."""
        try:
            self.__m_auto_dismiss_s: float = auto_dismiss_s
            self.__m_window: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningWindow") from exc
        finally:
            pass

    def m_show(
        self,
        on_action: Callable[[GameWarningAction], bool],
        offered: frozenset[GameWarningAction] = frozenset(GameWarningAction),
    ) -> ServiceResult[bool]:
        """Open the window with the offered buttons.

        on_action runs after a button, a hotkey or the countdown.
        """
        try:
            if sys.platform != "win32":
                return ServiceResult.s_Err("The warning needs Windows", StatusCode.ERROR)
            self.m_close()
            ready = threading.Event()
            threading.Thread(
                target=self.__m_run,
                args=(on_action, offered, ready),
                name=GameWarningConstants.WINDOW_THREAD_NAME,
                daemon=True,
            ).start()
            if not ready.wait(GameWarningConstants.WINDOW_READY_TIMEOUT_S) or not self.__m_window:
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
            close = WindowMessage.CLOSE
            return bool(window) and self.__m_post(window, close, 0)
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
        self,
        on_action: Callable[[GameWarningAction], bool],
        offered: frozenset[GameWarningAction],
        ready: threading.Event,
    ) -> bool:
        """Thread body: show, handle messages until closed, then carry out the choice."""
        if sys.platform != "win32":
            return False
        painter: GameWarningPainter | None = None
        hotkeys: GlobalHotkeyListener | None = None
        try:
            user = ctypes.WinDLL("user32")
            window, painter = self.__m_build(user)
            painter.m_set_offered(offered)
            handler = GameWarningMessageHandler(user, window, painter, self.__m_auto_dismiss_s)
            attached = handler.m_attach()
            hotkeys = GlobalHotkeyListener(
                GameWarningButton.HOTKEY_MODIFIERS,
                {
                    button.m_get_key_code(): self.__m_make_command(window, index)
                    for index, button in enumerate(GameWarningConstants.BUTTONS)
                    if button.m_action in offered
                },
                GameWarningConstants.HOTKEY_THREAD_NAME,
                GameWarningConstants.HOTKEY_READY_TIMEOUT_S,
            )
            hotkeys.m_start()
            self.__m_label_hotkeys(painter, offered, hotkeys.m_get_registered())
            user.SetTimer(ctypes.c_void_p(window), 1, GameWarningConstants.TIMER_MS, None)
            user.ShowWindow(ctypes.c_void_p(window), self.SHOW_WITHOUT_FOCUS)
            self.__m_window = window
            ready.set()
            received = wintypes.MSG()
            while attached and user.GetMessageW(ctypes.byref(received), None, 0, 0) > 0:
                user.DispatchMessageW(ctypes.byref(received))
            if self.__m_window == window:
                self.__m_window = 0
            choice = handler.m_get_choice()
            return True if choice is None else on_action(choice)
        except Exception as exc:
            RuntimeLog.s_Error(
                "The game warning window failed", RuntimeEventCategory.LIFECYCLE, exc=exc
            )
            return False
        finally:
            ready.set()
            if hotkeys is not None:
                hotkeys.m_stop()
            if painter is not None:
                painter.m_close()

    def __m_label_hotkeys(
        self,
        painter: GameWarningPainter,
        offered: frozenset[GameWarningAction],
        registered: frozenset[int],
    ) -> bool:
        """Name only the hotkeys Windows gave us, and log the ones another program owns."""
        try:
            owned: list[GameWarningAction] = []
            taken: list[str] = []
            for button in GameWarningConstants.BUTTONS:
                if button.m_get_key_code() in registered:
                    owned.append(button.m_action)
                elif button.m_action in offered:
                    taken.append(button.m_get_hotkey_label())
            painter.m_set_hotkeys(frozenset(owned))
            if taken:
                message = f"Warning hotkeys not available: {', '.join(taken)}"
                RuntimeLog.s_Warning(message, RuntimeEventCategory.LIFECYCLE)
            return not taken
        except Exception:
            return False
        finally:
            pass

    def __m_make_command(self, window: int, index: int) -> Callable[[], bool]:
        """A hotkey does what a click on its button does."""
        try:
            button = GameWarningMessageHandler.FIRST_BUTTON_ID + index
            command = WindowMessage.COMMAND
            return lambda: self.__m_post(window, command, button)
        except Exception as exc:
            raise RuntimeError(f"Warning hotkey failed: {exc}") from exc
        finally:
            pass

    def __m_build(self, user: ctypes.CDLL) -> tuple[int, GameWarningPainter]:
        """Create the hidden window in the top right corner, sharp at any screen scaling."""
        try:
            pointer = ctypes.c_void_p
            user.SetThreadDpiAwarenessContext(pointer(self.SHARP_ON_EVERY_MONITOR))
            user.CreateWindowExW.restype = pointer
            place = (0, 0, 1, 1)
            window = user.CreateWindowExW(
                self.EX_STYLE,
                self.CLASS_NAME,
                GameWarningConstants.TITLE,
                self.STYLE,
                *place,
                None,
                None,
                None,
                None,
            )
            if not window:
                raise RuntimeError("Windows refused the window")
            painter = GameWarningPainter(
                user.GetDpiForWindow(pointer(window)) / GameWarningThemeConstants.BASE_DPI
            )
            width, height = painter.m_get_size()
            left = max(0, user.GetSystemMetrics(0) - width - GameWarningConstants.MARGIN_PX)
            user.SetWindowPos(
                pointer(window),
                None,
                left,
                GameWarningConstants.MARGIN_PX,
                width,
                height,
                self.KEEP_ORDER_AND_FOCUS,
            )
            look = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute  # ignored before Windows 11
            for attribute, value in (
                (self.CORNER_ATTRIBUTE, self.ROUND_CORNERS),
                (self.BORDER_ATTRIBUTE, GameWarningThemeConstants.BORDER_COLOR),
            ):
                look(pointer(window), attribute, ctypes.byref(ctypes.c_int(value)), 4)
            return int(window), painter
        except Exception as exc:
            raise RuntimeError(f"Warning window failed: {exc}") from exc
        finally:
            pass
