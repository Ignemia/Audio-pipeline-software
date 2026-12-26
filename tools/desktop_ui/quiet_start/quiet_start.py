"""Shows a window without disturbing what somebody is doing on the computer."""

import ctypes
import sys
from collections.abc import Callable
from ctypes import wintypes
from typing import Any


class QuietStart:
    """Dear PyGui activates its window when it shows it, and has no option against that.

    A Windows hook for this thread alone refuses the activation. The window is made outside the
    screen and only then put in its place, behind all others, so it never covers anything, not
    even for one picture. ShowWindow is not used: it lifts a window to the front even when it does
    not activate it. When the hook is gone, a click brings it to the front as usual.
    """

    HOOK_CBT: int = 5  # Windows asks before it activates, creates or moves a window
    ACTIVATE: int = 5  # the question that is refused
    REFUSED: int = 1
    OUTSIDE: int = -32000  # pixels; where a window is made
    BOTTOM: int = 1  # behind all others
    KEEP: int = 0x0001 | 0x0010 | 0x0040  # the size stays; shown, but not activated
    RESIZE: int = 0x0004 | 0x0010  # the order of the windows stays, and it is not activated
    LONGEST_NAME: int = 256
    DARK: int = 20  # DWMWA_USE_IMMERSIVE_DARK_MODE
    ANSWERS: int = -4  # what answers the messages of a window
    PER_SCREEN: int = -4  # sharp on every screen, also after moving to another one
    POINTS: float = 96.0  # per inch at 100 %
    HOOK: Any = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(
        ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    @staticmethod
    def s_User() -> Any:
        """Return the Windows calls for windows, with the types that 64 bits need."""
        try:
            user = ctypes.WinDLL("user32")
            user.SetWindowsHookExW.restype = wintypes.HHOOK
            user.SetWindowsHookExW.argtypes = (
                ctypes.c_int, QuietStart.HOOK, wintypes.HINSTANCE, wintypes.DWORD)
            user.CallNextHookEx.restype = ctypes.c_ssize_t
            user.CallNextHookEx.argtypes = (
                wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
            user.UnhookWindowsHookEx.argtypes = (wintypes.HHOOK,)
            user.SetWindowPos.argtypes = (
                wintypes.HWND, wintypes.HWND, *(ctypes.c_int,) * 4, wintypes.UINT)
            user.GetDpiForWindow.argtypes = (wintypes.HWND,)
            user.SetProcessDpiAwarenessContext.argtypes = (ctypes.c_void_p,)
            return user
        except (AttributeError, OSError) as exc:
            raise RuntimeError(f"these windows need Windows 10 or newer: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Find(title: str) -> int:
        """Return Dear PyGui's window in this thread, 0 without one; also one that is hidden.

        It names the kind of its window after the title.
        """
        try:
            user, found = QuietStart.s_User(), list[int]()
            kind = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def Note(handle: int, _: int) -> bool:
                """Look at one window and go on until it is found."""
                name = ctypes.create_unicode_buffer(QuietStart.LONGEST_NAME)
                user.GetClassNameW(wintypes.HWND(handle), name, len(name))
                if name.value == title:
                    found.append(handle)
                return not found

            thread = ctypes.WinDLL("kernel32").GetCurrentThreadId()
            user.EnumThreadWindows(thread, kind(Note), 0)
            return found[0] if found else 0
        except (AttributeError, OSError) as exc:
            raise RuntimeError(f"the windows cannot be listed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Show(show: Callable[[], int], place: tuple[int, int]) -> int:
        """Call show, which makes a window OUTSIDE and returns its handle, then put it in place.

        Returns how many activations were refused. Without a hook nothing is shown.
        """
        user, hook, refused = QuietStart.s_User(), None, []
        try:
            def Answer(code: int, first: int, second: int) -> int:
                """Refuse to activate; everything else goes on."""
                if code == QuietStart.ACTIVATE:
                    refused.append(first)
                    return QuietStart.REFUSED
                return int(user.CallNextHookEx(None, code, first, second))

            asked = QuietStart.HOOK(Answer)
            thread = ctypes.WinDLL("kernel32").GetCurrentThreadId()
            hook = user.SetWindowsHookExW(QuietStart.HOOK_CBT, asked, None, thread)
            if not hook:
                raise RuntimeError("Windows does not let this window start quietly")
            handle = show()
            if not handle:
                raise RuntimeError("no window was made")
            user.SetWindowPos(handle, QuietStart.BOTTOM, *place, 0, 0, QuietStart.KEEP)
            return len(refused)
        except (AttributeError, OSError) as exc:
            raise RuntimeError(f"the window cannot start quietly: {exc}") from exc
        finally:
            if hook:
                user.UnhookWindowsHookEx(hook)

    @staticmethod
    def s_SetAware() -> float:
        """Declare the program sharp on scaled screens; returns the scale of the main screen."""
        try:
            if sys.platform != "win32":
                return 1.0
            user = QuietStart.s_User()
            user.SetProcessDpiAwarenessContext(QuietStart.PER_SCREEN)  # fails when already done
            return float(user.GetDpiForSystem()) / QuietStart.POINTS
        except (AttributeError, OSError, RuntimeError):
            return 1.0
        finally:
            pass

    @staticmethod
    def s_Scale(handle: int) -> float:
        """Return the scale of the screen that a window is on."""
        try:
            return float(QuietStart.s_User().GetDpiForWindow(handle)) / QuietStart.POINTS or 1.0
        except (AttributeError, OSError, RuntimeError):
            return 1.0
        finally:
            pass

    @staticmethod
    def s_Resize(handle: int, size: tuple[int, int]) -> bool:
        """Give a window another size; Dear PyGui's own call for it would bring it to the front."""
        try:
            user, frame = QuietStart.s_User(), wintypes.RECT()
            user.GetWindowRect(wintypes.HWND(handle), ctypes.byref(frame))
            return bool(user.SetWindowPos(
                handle, None, frame.left, frame.top, *size, QuietStart.RESIZE))
        except (AttributeError, OSError, RuntimeError):
            return False
        finally:
            pass

    @staticmethod
    def s_Dark(handle: int) -> bool:
        """Give a window a dark title bar, as today's window has."""
        try:
            wanted = ctypes.c_int(1)
            return ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(
                wintypes.HWND(handle), QuietStart.DARK, ctypes.byref(wanted),
                ctypes.sizeof(wanted)) == 0
        except (AttributeError, OSError):
            return False
        finally:
            pass

    @staticmethod
    def s_Close(handle: int) -> bool:
        """Close a window whose Dear PyGui context is gone.

        destroy_context leaves the window open, and the next message for it would call into memory
        that is free by then. So Windows answers its messages from here on.
        """
        try:
            user = QuietStart.s_User()
            user.SetWindowLongPtrW.restype = ctypes.c_void_p
            user.SetWindowLongPtrW.argtypes = (wintypes.HWND, ctypes.c_int, ctypes.c_void_p)
            if not user.IsWindow(wintypes.HWND(handle)):
                return False
            answer = ctypes.cast(user.DefWindowProcW, ctypes.c_void_p)
            user.SetWindowLongPtrW(handle, QuietStart.ANSWERS, answer)
            return bool(user.DestroyWindow(wintypes.HWND(handle)))
        except (AttributeError, OSError, RuntimeError):
            return False
        finally:
            pass
