"""Uses a Dear PyGui window like a person: with messages for the mouse and the keys."""

import ctypes
import time
from collections.abc import Callable, Iterator
from ctypes import wintypes
from typing import Any

from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.quiet_start import QuietStart
from tools.vad_training.torch_module_host import TorchModuleHost


class DesktopScript:
    """The steps are a generator that runs between the pictures; each yield waits for one.

    The messages go to the window only: the real mouse and keyboard are never touched.
    """

    MOVE: int = 0x0200
    AWAY: int = 0x02A3  # Windows says that the real mouse is elsewhere
    HOOK_READ: int = 3  # sees every message before the window does
    LEFT: tuple[int, int] = (0x0201, 0x0202)  # down, up
    RIGHT: tuple[int, int] = (0x0204, 0x0205)
    WHEEL: int = 0x020A
    FOCUS: int = 0x0007  # says that keys go to the window; does not give it the focus
    KEYS: tuple[int, int] = (0x0100, 0x0101)
    LETTER: int = 0x0102
    RETURN: int = 0x0D
    NOTCH: int = 120
    LONGEST: float = 40.0  # seconds until a script is given up

    def __init__(
        self, loop: DesktopLoop, steps: Callable[["DesktopScript"], Iterator[Any]]
    ) -> None:
        """Put the steps into the loop; the window closes after the last one."""
        try:
            self.m_ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.m_loop: DesktopLoop = loop
            self.m_done: bool = False
            self.__m_told: bool = False
            self.__m_until: float = time.monotonic() + self.LONGEST
            self.__m_look: Callable[[], bool] = loop.m_look
            self.__m_steps: Iterator[Any] = steps(self)
            self.m_error: Exception | None = None
            loop.m_look = self.m_step
            self.__m_filter: Any = QuietStart.HOOK(self.__m_read)  # kept while it is in use
            self.__m_hook: Any = QuietStart.s_User().SetWindowsHookExW(
                self.HOOK_READ, self.__m_filter, None,
                ctypes.WinDLL("kernel32").GetCurrentThreadId())
        except Exception as exc:
            raise RuntimeError("Failed to initialize DesktopScript") from exc
        finally:
            pass

    def __m_read(self, code: int, first: int, second: int) -> int:
        """Drop the message that the mouse is elsewhere; only the script moves it."""
        try:
            message = wintypes.MSG.from_address(second)
            if message.message == self.AWAY:
                message.message = 0
            return int(QuietStart.s_User().CallNextHookEx(None, code, first, second))
        except Exception:
            return 0
        finally:
            pass

    def m_step(self) -> bool:
        """Go on with the script before a picture."""
        try:
            self.__m_look()
            if not self.__m_told:
                self.__m_told = self.m_post(self.FOCUS)
            if time.monotonic() > self.__m_until:
                raise TimeoutError("the script takes too long")
            next(self.__m_steps)
            return True
        except StopIteration:
            self.m_done = True
            self.m_loop.m_stop()
            return False
        except Exception as exc:
            self.m_error = exc
            self.m_loop.m_stop()
            return False
        finally:
            pass

    def m_check(self) -> bool:
        """Raise what went wrong in the script; call it when the window is closed."""
        try:
            QuietStart.s_User().UnhookWindowsHookEx(self.__m_hook)
            if self.m_error is not None:
                raise self.m_error
            assert self.m_done, "the window closed before the script had ended"
            return True
        except Exception:
            raise
        finally:
            pass

    def m_post(self, message: int, first: int = 0, second: int = 0) -> bool:
        """Send a message to the window."""
        try:
            post = ctypes.WinDLL("user32").PostMessageW
            post.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
            return bool(post(self.m_loop.m_handle, message, first, second))
        except Exception:
            raise
        finally:
            pass

    def m_point(self, item: int, across: float = 0.5, down: float = 0.5) -> tuple[int, int]:
        """Return a place in a control."""
        try:
            left, top = self.m_ui.get_item_rect_min(item)
            wide, high = self.m_ui.get_item_rect_size(item)
            return round(left + across * wide), round(top + down * high)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Place(x: int, y: int) -> int:
        """Return a place as Windows writes it."""
        try:
            return x & 0xFFFF | (y & 0xFFFF) << 16
        except Exception:
            raise
        finally:
            pass

    def m_hover(self, place: tuple[int, int], held: int = 0, pictures: int = 2) -> Iterator[None]:
        """Move the mouse to a place and let some pictures pass."""
        try:
            self.m_post(self.MOVE, held, self.s_Place(*place))
            for _ in range(pictures):
                yield
        except Exception:
            raise
        finally:
            pass

    def m_mouse(
        self, start: tuple[int, int], end: tuple[int, int] | None = None, right: bool = False,
        pieces: int = 6,
    ) -> Iterator[None]:
        """Click at a place, or drag to another one."""
        try:
            down, up = self.RIGHT if right else self.LEFT
            held, last = 2 if right else 1, end or start
            yield from self.m_hover(start)
            self.m_post(down, held, self.s_Place(*start))
            yield from self.m_hover(start, held)
            for piece in range(1, pieces + 1 if end else 1):
                share = piece / pieces
                yield from self.m_hover(
                    (round(start[0] + share * (last[0] - start[0])),
                     round(start[1] + share * (last[1] - start[1]))), held)
            self.m_post(up, 0, self.s_Place(*last))
            yield from self.m_hover(last, 0, 4)
        except Exception:
            raise
        finally:
            pass

    def m_wheel(self, notches: int) -> bool:
        """Turn the wheel where the mouse is."""
        try:
            return self.m_post(self.WHEEL, (notches * self.NOTCH & 0xFFFF) << 16)
        except Exception:
            raise
        finally:
            pass

    def m_type(self, item: int, text: str) -> Iterator[None]:
        """Double click a field, which picks the word in it, write over it and press Return."""
        try:
            yield from self.m_mouse(self.m_point(item, 0.2))
            yield from self.m_mouse(self.m_point(item, 0.2))
            for letter in text:
                self.m_post(self.LETTER, ord(letter))
                yield
            for message in self.KEYS:
                self.m_post(message, self.RETURN, 0x1C0001)
                yield
            yield
            yield
        except Exception:
            raise
        finally:
            pass
