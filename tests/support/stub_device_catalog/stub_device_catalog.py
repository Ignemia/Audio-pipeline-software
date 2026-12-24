"""Device catalog of a scripted computer."""

from src.dsp_inference import GpuAdapterInfo, GpuVendor, InferenceDeviceCatalog, NpuProbe
from tests.support.stub_gpu_adapter_probe import StubGpuAdapterProbe


class StubDeviceCatalog(InferenceDeviceCatalog):
    """The real catalog around scripted cards, an optional NPU, or an Apple computer."""

    INTEL_NPU: tuple[str, str] = ("Intel(R) AI Boost", "PCI\\VEN_8086&DEV_AD1D")

    def __init__(
        self,
        cards: tuple[GpuAdapterInfo, ...] = (),
        npus: tuple[tuple[str, str], ...] = (),
        is_apple: bool = False,
    ) -> None:
        """Keep the script."""
        try:
            super().__init__(StubGpuAdapterProbe(cards), NpuProbe(lambda: npus), is_apple)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Card(
        index: int, name: str, vendor: GpuVendor, memory_mb: int, bus: int | None = None
    ) -> GpuAdapterInfo:
        """Return a card in its own slot; bus None hides the slot."""
        try:
            place = None if bus is None else (bus, 0, 0)
            return GpuAdapterInfo(index, name, vendor, memory_mb, bus=place)
        except Exception:
            raise
        finally:
            pass
