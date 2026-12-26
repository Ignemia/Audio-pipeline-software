"""Shows a hand over what can be pressed."""

import ctypes
from collections.abc import Callable
from ctypes import wintypes
from typing import Any

from tools.desktop_ui.quiet_start import QuietStart


class PagePointer:
    """Dear PyGui always answers with an arrow when Windows asks for the pointer. So the question
    is answered here; every other message goes on to Dear PyGui.
    """

    QUESTION: int = 0x0020  # WM_SETCURSOR
    INSIDE: int = 1  # the mouse is over the contents, not over the edge or the title
    KIND: Any = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(
        ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

    def __init__(self, answer: Callable[[], int]) -> None:
        """answer returns the number of the pointer that belongs where the mouse is."""
        try:
            self.__m_answer: Callable[[], int] = answer
            self.m_shown: int = 0
            self.__m_before: Any = None
            self.__m_reply: Any = self.KIND(self.m_reply)  # kept while Windows uses it
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PagePointer: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_User() -> Any:
        """Return the calls of Windows with their types."""
        try:
            user = QuietStart.s_User()
            user.SetWindowLongPtrW.restype = ctypes.c_void_p
            user.SetWindowLongPtrW.argtypes = (wintypes.HWND, ctypes.c_int, ctypes.c_void_p)
            user.CallWindowProcW.restype = ctypes.c_ssize_t
            user.CallWindowProcW.argtypes = (
                ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
            user.LoadCursorW.restype = wintypes.HANDLE
            user.LoadCursorW.argtypes = (wintypes.HINSTANCE, ctypes.c_void_p)
            user.SetCursor.argtypes = (wintypes.HANDLE,)
            return user
        except Exception:
            raise
        finally:
            pass

    def m_attach(self, handle: int) -> bool:
        """Begin to answer for a window."""
        try:
            reply = ctypes.cast(self.__m_reply, ctypes.c_void_p)
            self.__m_user: Any = self.s_User()
            self.__m_before = self.__m_user.SetWindowLongPtrW(handle, QuietStart.ANSWERS, reply)
            return self.m_set(self.__m_answer())
        except Exception:
            raise
        finally:
            pass

    def m_reply(self, handle: int, message: int, first: int, second: int) -> int:
        """Answer one message."""
        try:
            if message == self.QUESTION and second & 0xFFFF == self.INSIDE:
                self.m_set(self.__m_answer())
                return 1
            return int(self.__m_user.CallWindowProcW(
                self.__m_before, handle, message, first, second))
        except Exception:
            raise
        finally:
            pass

    def m_set(self, number: int) -> bool:
        """Show a pointer of Windows."""
        try:
            self.m_shown = number
            self.__m_user.SetCursor(self.__m_user.LoadCursorW(None, number))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_look(self, inside: bool) -> bool:
        """Something else lies under a mouse that does not move: show what belongs there."""
        try:
            number = self.__m_answer()
            if self.__m_before is None or not inside or number == self.m_shown:
                return False
            return self.m_set(number)
        except Exception:
            raise
        finally:
            pass
