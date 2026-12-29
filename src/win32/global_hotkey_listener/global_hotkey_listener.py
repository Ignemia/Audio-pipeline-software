"""System-wide hotkeys, so a full-screen game does not have to be left."""

import ctypes
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes

from src.win32.enums import WindowMessage


class GlobalHotkeyListener:
    """Owns one thread with a Windows message loop; the keys are free again after m_stop."""

    def __init__(
        self,
        modifiers: int,
        actions: dict[int, Callable[[], object]],
        thread_name: str,
        ready_timeout_s: float,
    ) -> None:
        """actions maps virtual key codes to what they do.

        thread_name names the listener's thread; ready_timeout_s is how long m_start waits for it.
        """
        try:
            self.__m_thread_name: str = thread_name
            self.__m_ready_timeout_s: float = ready_timeout_s
            self.__m_modifiers: int = modifiers
            self.__m_actions: dict[int, Callable[[], object]] = dict(actions)
            self.__m_thread_id: int = 0
            self.__m_registered: frozenset[int] = frozenset()
            self.__m_ready: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize GlobalHotkeyListener") from exc
        finally:
            pass

    def m_start(self) -> bool:
        """Register the keys; False when this is not Windows or it already runs."""
        try:
            if sys.platform != "win32" or self.__m_thread is not None:
                return False
            self.__m_thread = threading.Thread(
                target=self.__m_run, name=self.__m_thread_name, daemon=True
            )
            self.__m_thread.start()
            return self.__m_ready.wait(self.__m_ready_timeout_s)
        except Exception:
            return False
        finally:
            pass

    def m_get_registered(self) -> frozenset[int]:
        """Return the key codes Windows gave to this listener; another program owns the rest."""
        try:
            return self.__m_registered
        except Exception:
            return frozenset()
        finally:
            pass

    def m_stop(self) -> bool:
        """End the message loop."""
        try:
            if sys.platform != "win32" or self.__m_thread is None:
                return False
            self.__m_ready.wait(self.__m_ready_timeout_s)
            self.__m_thread = None
            user = ctypes.WinDLL("user32")
            return bool(user.PostThreadMessageW(self.__m_thread_id, WindowMessage.QUIT, 0, 0))
        except Exception:
            return False
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: register, wait for keys, unregister. A key taken elsewhere is skipped."""
        if sys.platform != "win32":
            return False
        user = ctypes.WinDLL("user32")
        try:
            message = wintypes.MSG()
            user.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # creates the queue
            self.__m_thread_id = int(ctypes.WinDLL("kernel32").GetCurrentThreadId())
            self.__m_registered = frozenset(
                key
                for key in self.__m_actions
                if user.RegisterHotKey(None, key, self.__m_modifiers, key)
            )
            self.__m_ready.set()
            while user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                action = self.__m_actions.get(message.wParam)  # the id is the key code
                if message.message == WindowMessage.HOTKEY and action is not None:
                    action()
            return True
        except Exception:
            return False
        finally:
            for key in self.__m_actions:
                if key in self.__m_registered:
                    user.UnregisterHotKey(None, key)
