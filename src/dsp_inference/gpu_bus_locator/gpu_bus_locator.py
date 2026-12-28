"""Where a graphics card sits on the PCI bus: tells two equal cards from one card listed twice."""

from src.win32 import GraphicsKernel


class GpuBusLocator:
    """Asks the Windows graphics kernel; no driver or card work is started."""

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
            address = GraphicsKernel.s_AdapterAddress(luid_low, luid_high)
            return GpuBusLocator.c_ToSlot(*address) if address is not None else None
        except Exception:
            return None
        finally:
            pass
