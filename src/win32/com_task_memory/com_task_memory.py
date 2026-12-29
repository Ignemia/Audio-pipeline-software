"""Memory that a COM call allocated for its caller."""

import ctypes
import sys
from typing import Any


class ComTaskMemory:
    """Gives task memory back to COM, with the argument type declared."""

    @staticmethod
    def s_Free(pointer: Any) -> bool:
        """Free a pointer returned by COM; False for no pointer and on other systems."""
        try:
            if sys.platform != "win32" or not pointer:
                return False
            ole32 = ctypes.WinDLL("ole32")
            ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
            ole32.CoTaskMemFree.restype = None
            ole32.CoTaskMemFree(pointer)
            return True
        except Exception:
            return False
        finally:
            pass
