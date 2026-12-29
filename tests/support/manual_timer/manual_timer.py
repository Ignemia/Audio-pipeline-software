"""A stand-in for threading.Timer that only runs when a test fires it."""

from collections.abc import Callable
from types import ModuleType, SimpleNamespace
from typing import ClassVar

import pytest


class ManualTimer:
    """Keeps what threading.Timer was asked for; no thread and no clock."""

    CREATED: ClassVar[list["ManualTimer"]] = []

    def __init__(
        self, interval: float, function: Callable[..., object], args: tuple[object, ...] = ()
    ) -> None:
        """Note the wait, the action and its arguments."""
        try:
            self.m_interval: float = interval
            self.m_args: tuple[object, ...] = args
            self.m_started: bool = False
            self.m_cancelled: bool = False
            self.daemon: bool = False
            self.name: str = ""
            self.__m_function: Callable[..., object] = function
            ManualTimer.CREATED.append(self)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Install(patch: pytest.MonkeyPatch, module: ModuleType) -> list["ManualTimer"]:
        """Give module this class as its threading.Timer; return the timers it creates."""
        try:
            ManualTimer.CREATED.clear()
            patch.setattr(module, "threading", SimpleNamespace(Timer=ManualTimer))
            return ManualTimer.CREATED
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Note that the wait began."""
        try:
            self.m_started = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_cancel(self) -> bool:
        """Note that the timer was called off."""
        try:
            self.m_cancelled = True
            return True
        except Exception:
            raise
        finally:
            pass

    start = m_start  # the names threading.Timer's callers use
    cancel = m_cancel

    def m_fire(self) -> object:
        """Run the action, as the timer thread would; also for one that lost a race to cancel."""
        try:
            return self.__m_function(*self.m_args)
        except Exception:
            raise
        finally:
            pass
