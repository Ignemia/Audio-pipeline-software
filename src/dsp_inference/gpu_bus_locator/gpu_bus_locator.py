"""Where a graphics card sits on the PCI bus: tells two equal cards from one card listed twice."""

import ctypes
import sys

from src.win32 import D3dkmtOpenAdapterStruct, D3dkmtQueryAdapterStruct


class GpuBusLocator:
    """Asks the Windows graphics kernel; no driver or card work is started."""

    TYPE_ADAPTER_ADDRESS: int = 6
    NO_SLOT: int = 0xFFFF

    @staticmethod
    def c_ToSlot(bus: int, device: int, function: int) -> tuple[int, int, int] | None:
        """Virtual displays copy a card's name but have no slot: they give None."""
        try:
            if GpuBusLocator.NO_SLOT in (device, function):
                return None
            return (bus, device, function)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Locate(luid_low: int, luid_high: int) -> tuple[int, int, int] | None:
        """Return bus, device and function of an adapter, or None when Windows does not say."""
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
                GpuBusLocator.TYPE_ADAPTER_ADDRESS,
                ctypes.cast(address, ctypes.c_void_p),
                ctypes.sizeof(address),
            )
            status = gdi.D3DKMTQueryAdapterInfo(ctypes.byref(query))
            closing = ctypes.c_uint(opening.Handle)
            gdi.D3DKMTCloseAdapter(ctypes.byref(closing))
            return GpuBusLocator.c_ToSlot(*address) if status == 0 else None
        except Exception:
            return None
        finally:
            pass
