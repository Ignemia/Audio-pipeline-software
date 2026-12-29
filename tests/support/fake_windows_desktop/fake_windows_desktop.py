"""Windows stand-in for the game probe: one front window, running programs and Steam's record."""

import contextlib
from functools import partial
from types import SimpleNamespace
from typing import Any


class FakeWindowsDesktop:
    """Set the public attributes, then hand out the fake libraries the probe asks for."""

    WINDOW: int = 77
    MONITOR: int = 5
    SCREEN: tuple[int, int, int, int] = (0, 0, 2560, 1440)

    def __init__(self) -> None:
        """Start with a plain desktop: no window in front, no game, no Steam game."""
        try:
            self.m_window: int = 0
            self.m_pid: int = 4321
            self.m_style: int = 0
            self.m_area: tuple[int, int, int, int] = self.SCREEN
            self.m_class_name: str = "UnrealWindow"
            self.m_program: str = "game.exe"
            self.m_is_exclusive: bool = False
            self.m_steam_app: int | None = None
            self.m_alive: set[int] = set()
            self.m_started: dict[int, int] = {}
        except Exception:
            raise
        finally:
            pass

    def m_library(self, name: str) -> SimpleNamespace:
        """Stand in for ctypes.WinDLL("user32") and ("shell32")."""
        try:
            if name == "shell32":
                return SimpleNamespace(
                    SHQueryUserNotificationState=partial(self.__m_notification_state)
                )
            return SimpleNamespace(
                GetForegroundWindow=partial(self.__m_front_window),
                GetWindowThreadProcessId=partial(self.__m_window_process),
                GetWindowLongW=partial(self.__m_window_style),
                MonitorFromWindow=partial(self.__m_monitor),
                GetWindowRect=partial(self.__m_window_area),
                GetMonitorInfoW=partial(self.__m_monitor_info),
                GetClassNameW=partial(self.__m_window_class),
            )
        except Exception:
            raise
        finally:
            pass

    def m_registry(self) -> SimpleNamespace:
        """Stand in for the winreg module."""
        try:
            return SimpleNamespace(
                HKEY_CURRENT_USER=0,
                OpenKey=partial(self.__m_open_key),
                QueryValueEx=partial(self.__m_query_value),
            )
        except Exception:
            raise
        finally:
            pass

    def m_process(self, pid: int) -> contextlib.AbstractContextManager[SimpleNamespace]:
        """Stand in for ProcessHandle."""
        try:
            return contextlib.nullcontext(
                SimpleNamespace(
                    m_is_running=lambda: pid in self.m_alive,
                    m_get_program_name=lambda: self.m_program,
                    m_get_start_time=lambda: self.m_started.get(pid, 1),
                )
            )
        except Exception:
            raise
        finally:
            pass

    def __m_notification_state(self, state: Any) -> int:
        """Report the Direct3D full-screen state (3) or an ordinary desktop (5)."""
        try:
            state._obj.value = 3 if self.m_is_exclusive else 5
            return 0
        except Exception:
            raise
        finally:
            pass

    def __m_front_window(self) -> int:
        """Return the window in front."""
        try:
            return self.m_window
        except Exception:
            raise
        finally:
            pass

    def __m_window_process(self, window: Any, pid: Any) -> int:
        """Write the process id of the window."""
        try:
            pid._obj.value = self.m_pid
            return 1 if window else 0
        except Exception:
            raise
        finally:
            pass

    def __m_window_style(self, window: Any, index: int) -> int:
        """Return the window style bits."""
        try:
            return self.m_style if window and index else 0
        except Exception:
            raise
        finally:
            pass

    def __m_monitor(self, window: Any, flags: int) -> int:
        """Return the screen of the window."""
        try:
            return self.MONITOR if window and flags else 0
        except Exception:
            raise
        finally:
            pass

    def __m_window_area(self, window: Any, area: Any) -> int:
        """Write the window rectangle."""
        try:
            rect = area._obj
            rect.left, rect.top, rect.right, rect.bottom = self.m_area
            return 1 if window else 0
        except Exception:
            raise
        finally:
            pass

    def __m_monitor_info(self, monitor: Any, info: Any) -> int:
        """Write the screen rectangle into MONITORINFO."""
        try:
            info._obj[1:5] = self.SCREEN
            return 1 if monitor else 0
        except Exception:
            raise
        finally:
            pass

    def __m_window_class(self, window: Any, buffer: Any, capacity: int) -> int:
        """Write the window class name."""
        try:
            buffer.value = self.m_class_name[: capacity - 1]
            return len(buffer.value) if window else 0
        except Exception:
            raise
        finally:
            pass

    def __m_open_key(self, root: int, path: str) -> contextlib.AbstractContextManager[str]:
        """Open Steam's key; a missing Steam raises like the registry does."""
        try:
            if self.m_steam_app is None:
                raise FileNotFoundError(f"{root}\\{path}")
            return contextlib.nullcontext(path)
        except Exception:
            raise
        finally:
            pass

    def __m_query_value(self, key: str, name: str) -> tuple[int | None, int]:
        """Return the running Steam application id and its registry type."""
        try:
            return (self.m_steam_app, 4) if key and name else (0, 4)
        except Exception:
            raise
        finally:
            pass
