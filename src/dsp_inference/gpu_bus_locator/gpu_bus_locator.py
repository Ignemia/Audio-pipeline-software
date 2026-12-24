"""Where a graphics card sits on the PCI bus: tells two equal cards from one card listed twice."""

import ctypes
import sys


class GpuBusLocator:
    """Asks the Windows graphics kernel; no driver or card work is started."""

    TYPE_ADAPTER_ADDRESS: int = 6
    NO_SLOT: int = 0xFFFF

    @staticmethod
    def s_ToSlot(bus: int, device: int, function: int) -> tuple[int, int, int] | None:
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

            class Opening(ctypes.Structure):
                """D3DKMT_OPENADAPTERFROMLUID layout."""

                _fields_ = [
                    ("LuidLow", ctypes.c_uint),
                    ("LuidHigh", ctypes.c_long),
                    ("Handle", ctypes.c_uint),
                ]

            class Query(ctypes.Structure):
                """D3DKMT_QUERYADAPTERINFO layout."""

                _fields_ = [
                    ("Handle", ctypes.c_uint),
                    ("Type", ctypes.c_int),
                    ("Data", ctypes.c_void_p),
                    ("Size", ctypes.c_uint),
                ]

            gdi = ctypes.WinDLL("gdi32")
            opening = Opening(luid_low, luid_high, 0)
            if gdi.D3DKMTOpenAdapterFromLuid(ctypes.byref(opening)) != 0:
                return None
            address = (ctypes.c_uint * 3)()
            query = Query(
                opening.Handle,
                GpuBusLocator.TYPE_ADAPTER_ADDRESS,
                ctypes.cast(address, ctypes.c_void_p),
                ctypes.sizeof(address),
            )
            status = gdi.D3DKMTQueryAdapterInfo(ctypes.byref(query))
            closing = ctypes.c_uint(opening.Handle)
            gdi.D3DKMTCloseAdapter(ctypes.byref(closing))
            return GpuBusLocator.s_ToSlot(*address) if status == 0 else None
        except Exception:
            return None
        finally:
            pass
