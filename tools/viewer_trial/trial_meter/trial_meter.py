"""Measures the trial while it runs."""

import ctypes
import sys
import time
from collections import deque
from ctypes import wintypes


class TrialMeter:
    """What the line at the bottom shows: pictures, their time, processor and memory."""

    OVER_SECONDS: float = 1.0  # for pictures a second and the processor
    SLOWEST_SECONDS: float = 10.0
    MEGABYTE: float = 1048576.0

    def __init__(self) -> None:
        """Begin to measure."""
        try:
            self.__m_pictures: deque[tuple[float, float]] = deque()  # when, milliseconds
            self.__m_since: float = time.perf_counter()
            self.__m_worked: float = time.process_time()
            self.__m_shares: tuple[float, float] = (0.0, 0.0)  # pictures a second, processor %
            self.__m_count: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrialMeter") from exc
        finally:
            pass

    def m_add(self, picture_ms: float) -> bool:
        """Count a picture; True once a second, when there are new numbers."""
        try:
            now = time.perf_counter()
            self.__m_pictures.append((now, picture_ms))
            self.__m_count += 1
            while now - self.__m_pictures[0][0] > self.SLOWEST_SECONDS:
                self.__m_pictures.popleft()
            passed = now - self.__m_since
            if passed < self.OVER_SECONDS:
                return False
            worked = time.process_time()
            self.__m_shares = (self.__m_count / passed,
                               100.0 * (worked - self.__m_worked) / passed)
            self.__m_since, self.__m_worked, self.__m_count = now, worked, 0
            return True
        except Exception:
            raise
        finally:
            pass

    def m_report(self) -> dict[str, float]:
        """Return pictures a second, the slowest picture, the share of one core, and memory."""
        try:
            return {
                "pictures": self.__m_shares[0], "processor": self.__m_shares[1],
                "slowest_ms": max((took for _, took in self.__m_pictures), default=0.0),
                "memory_mb": self.s_Memory(),
            }
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Memory() -> float:
        """Return the main memory in use by this program, in MB; 0 when it is not known."""
        try:
            if sys.platform != "win32":
                return 0.0

            class Counters(ctypes.Structure):
                """PROCESS_MEMORY_COUNTERS of Windows; part1 is the working set."""

                _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                            *((f"part{place}", ctypes.c_size_t) for place in range(8))]

            counters = Counters(size=ctypes.sizeof(Counters))
            system = ctypes.WinDLL("kernel32")
            system.GetCurrentProcess.restype = wintypes.HANDLE
            system.K32GetProcessMemoryInfo.argtypes = (
                wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD)
            system.K32GetProcessMemoryInfo(
                system.GetCurrentProcess(), ctypes.byref(counters), counters.size)
            return float(counters.part1) / TrialMeter.MEGABYTE
        except (AttributeError, OSError):
            return 0.0
        finally:
            pass
