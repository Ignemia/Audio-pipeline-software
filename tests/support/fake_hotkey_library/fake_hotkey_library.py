"""user32 and kernel32 stand-in for hotkeys: records registrations, delivers posted messages."""

import queue
from functools import partial
from types import SimpleNamespace
from typing import Any


class FakeHotkeyLibrary:
    """One message queue in memory; no key of the real machine is touched."""

    THREAD_ID: int = 4711
    MESSAGE_QUIT: int = 0x0012

    def __init__(self) -> None:
        """Nothing is registered and no message waits."""
        try:
            self.m_registered: list[tuple[int, int, int]] = []
            self.m_released: list[int] = []
            self.m_taken: set[int] = set()  # keys another program owns
            self.m_messages: queue.Queue[tuple[int, int]] = queue.Queue()
        except Exception:
            raise
        finally:
            pass

    def m_post(self, message: int, w_param: int) -> bool:
        """Queue one window message for the thread that waits."""
        try:
            self.m_messages.put((message, w_param))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_library(self, name: str) -> SimpleNamespace:
        """Stand in for ctypes.WinDLL("user32") and ("kernel32")."""
        try:
            if name == "kernel32":
                return SimpleNamespace(GetCurrentThreadId=partial(int, self.THREAD_ID))
            return SimpleNamespace(
                PeekMessageW=partial(self.__m_peek),
                RegisterHotKey=partial(self.__m_register),
                UnregisterHotKey=partial(self.__m_unregister),
                GetMessageW=partial(self.__m_get_message),
                PostThreadMessageW=partial(self.__m_post_to_thread),
            )
        except Exception:
            raise
        finally:
            pass

    def __m_peek(self, *_args: object) -> int:
        """The queue exists from the start."""
        try:
            return 0
        except Exception:
            raise
        finally:
            pass

    def __m_register(self, _window: object, key_id: int, modifiers: int, key: int) -> int:
        """Record one registered key; refuse one that is taken."""
        try:
            if key in self.m_taken:
                return 0
            self.m_registered.append((key_id, modifiers, key))
            return 1
        except Exception:
            raise
        finally:
            pass

    def __m_unregister(self, _window: object, key_id: int) -> int:
        """Record one released key."""
        try:
            self.m_released.append(key_id)
            return 1
        except Exception:
            raise
        finally:
            pass

    def __m_get_message(self, pointer: Any, *_args: object) -> int:
        """Block for the next message and write it into the MSG; 0 ends the loop."""
        try:
            message, w_param = self.m_messages.get(timeout=30.0)
            pointer._obj.message = message  # ctypes.byref keeps the structure here
            pointer._obj.wParam = w_param
            return 0 if message == self.MESSAGE_QUIT else 1
        except queue.Empty:
            return 0
        finally:
            pass

    def __m_post_to_thread(self, thread_id: int, message: int, w_param: int, _extra: int) -> int:
        """Deliver to the listener's thread only."""
        try:
            if thread_id != self.THREAD_ID:
                return 0
            self.m_messages.put((message, w_param))
            return 1
        except Exception:
            raise
        finally:
            pass
