"""Calls into the Windows graphics kernel (gdi32 D3DKMT functions)."""

import ctypes
import sys

from src.win32.d3dkmt_open_adapter_struct import D3dkmtOpenAdapterStruct
from src.win32.d3dkmt_query_adapter_struct import D3dkmtQueryAdapterStruct


class GraphicsKernel:
    """Asks and tells Windows about adapters and processes; no driver or card work is started."""

    TYPE_ADAPTER_ADDRESS: int = 6
    CALL_FAILED: int = -1

    @staticmethod
    def s_AdapterAddress(luid_low: int, luid_high: int) -> tuple[int, int, int] | None:
        """Return the raw bus, device and function of an adapter, or None."""
        try:
            if sys.platform != "win32":
                return None
            gdi = ctypes.WinDLL("gdi32")
            opening = D3dkmtOpenAdapterStruct(luid_low, luid_high, 0)
            if gdi.D3DKMTOpenAdapterFromLuid(ctypes.byref(opening)) != 0:
                return None
            address = (ctypes.c_uint * 3)()
            query = D3dkmtQueryAdapterStruct(
                opening.Handle,
                GraphicsKernel.TYPE_ADAPTER_ADDRESS,
                ctypes.cast(address, ctypes.c_void_p),
                ctypes.sizeof(address),
            )
            status = gdi.D3DKMTQueryAdapterInfo(ctypes.byref(query))
            closing = ctypes.c_uint(opening.Handle)
            gdi.D3DKMTCloseAdapter(ctypes.byref(closing))
            return (address[0], address[1], address[2]) if status == 0 else None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_SetSchedulingClass(handle: int, level: int) -> int:
        """Call D3DKMTSetProcessSchedulingPriorityClass; 0 is success."""
        try:
            if sys.platform != "win32":
                return GraphicsKernel.CALL_FAILED
            call = ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass
            call.argtypes = [ctypes.c_void_p, ctypes.c_int]
            return int(call(ctypes.c_void_p(handle), level))
        except Exception:
            return GraphicsKernel.CALL_FAILED
        finally:
            pass

    @staticmethod
    def s_GetSchedulingClass(handle: int) -> int:
        """Call D3DKMTGetProcessSchedulingPriorityClass; CALL_FAILED when it cannot be read."""
        try:
            if sys.platform != "win32":
                return GraphicsKernel.CALL_FAILED
            level = ctypes.c_int(GraphicsKernel.CALL_FAILED)
            call = ctypes.WinDLL("gdi32").D3DKMTGetProcessSchedulingPriorityClass
            call.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            status = int(call(ctypes.c_void_p(handle), ctypes.byref(level)))
            return level.value if status == 0 else GraphicsKernel.CALL_FAILED
        except Exception:
            return GraphicsKernel.CALL_FAILED
        finally:
            pass
