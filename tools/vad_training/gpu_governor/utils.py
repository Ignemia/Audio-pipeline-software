"""Reads the graphics card's load and memory from NVIDIA's nvml.dll, scoped to GpuGovernor."""

import ctypes
from typing import Any

from tools.app_log import AppLog

LIBRARY: str = r"C:\Windows\System32\nvml.dll"


def Governor_Open() -> tuple[Any, ...]:
    """Return (library, handle of the first card), or () when there is no NVIDIA card."""
    found: tuple[Any, ...] = ()
    try:
        library = ctypes.CDLL(LIBRARY)
        handle = ctypes.c_void_p()
        if library.nvmlInit_v2():
            return found
        if library.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle)):
            return found
        found = (library, handle)
        return found
    except (OSError, AttributeError) as exc:
        return AppLog.s_Expected(exc, ())
    finally:
        pass


def Governor_Read(card: tuple[Any, ...]) -> tuple[float, float, float]:
    """Return the load of all processes (0..1) and the used and total memory in bytes."""
    try:
        library, handle = card
        rates = (ctypes.c_uint * 2)()  # gpu, memory
        memory = (ctypes.c_ulonglong * 3)()  # total, free, used
        if library.nvmlDeviceGetUtilizationRates(handle, rates):
            raise OSError("the card's load cannot be read")
        if library.nvmlDeviceGetMemoryInfo(handle, memory):
            raise OSError("the card's memory cannot be read")
        return rates[0] / 100.0, float(memory[2]), float(memory[0])
    except Exception:
        raise
    finally:
        pass
