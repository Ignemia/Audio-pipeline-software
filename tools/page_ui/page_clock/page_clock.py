"""Calls that wait for their time."""

import heapq
import itertools
import time
import traceback
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog


class PageClock:
    """Those without a time are done as soon as all that happened is dealt with."""

    MOST: int = 200  # calls in a row, so that a window always gets its picture

    def __init__(self) -> None:
        """Nothing waits at first."""
        try:
            self.__m_numbers: Any = itertools.count(1)
            self.__m_times: list[tuple[float, int]] = []
            self.__m_idle: list[int] = []
            self.__m_calls: dict[int, Callable[[], Any]] = {}
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageClock: {exc}") from exc
        finally:
            pass

    def m_later(self, wait: float, action: Callable[[], Any]) -> str:
        """Call after so many thousandths of a second; below 0 as soon as possible."""
        try:
            number = next(self.__m_numbers)
            self.__m_calls[number] = action
            if wait < 0:
                self.__m_idle.append(number)
            else:
                heapq.heappush(self.__m_times, (time.perf_counter() + wait / 1000.0, number))
            return f"after#{number}"
        except Exception:
            raise
        finally:
            pass

    def m_cancel(self, name: str) -> bool:
        """Do not call it any more."""
        try:
            number = int(name.partition("#")[2] or 0)
            return self.__m_calls.pop(number, None) is not None
        except Exception:
            raise
        finally:
            pass

    def m_run(self) -> bool:
        """Do what is due; returns whether that was something."""
        try:
            done = False
            for _ in range(self.MOST):
                if self.__m_times and self.__m_times[0][0] <= time.perf_counter():
                    number = heapq.heappop(self.__m_times)[1]
                elif self.__m_idle:
                    number = self.__m_idle.pop(0)
                else:
                    break
                action = self.__m_calls.pop(number, None)
                if action is not None:
                    self.s_Do(action)
                    done = True
            return done
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Do(action: Callable[..., Any], *given: Any) -> Any:
        """Call something of a page; an error is logged and the window goes on, as in tkinter."""
        try:
            return action(*given)
        except Exception as exc:
            AppLog.s_Failed(exc)  # the window has no console
            traceback.print_exc()
            return None
        finally:
            pass
