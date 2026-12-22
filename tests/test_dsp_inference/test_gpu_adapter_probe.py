"""GpuAdapterProbe: vendor mapping, best-adapter choice and safe behaviour off Windows (M16)."""

from src.dsp_inference import GpuAdapterInfo, GpuAdapterProbe, GpuVendor
from src.dsp_inference.gpu_bus_locator import GpuBusLocator
from tests.support.stub_gpu_adapter_probe import StubGpuAdapterProbe


class TestGpuAdapterProbe:
    """Hardware detection drives which devices the app offers."""

    def test_adapters_and_best_pick(self) -> None:
        """A discrete card beats an integrated GPU; no adapter gives None."""
        try:
            integrated = GpuAdapterInfo(0, "AMD Radeon(TM) Graphics", GpuVendor.AMD, 512)
            card = GpuAdapterInfo(1, "NVIDIA GeForce RTX 5060 Ti", GpuVendor.NVIDIA, 16000)
            assert StubGpuAdapterProbe((integrated, card)).m_pick_best() is card
            assert StubGpuAdapterProbe(()).m_pick_best() is None
            assert GpuAdapterProbe.s_VendorFromPciId(0x10DE) == GpuVendor.NVIDIA
            assert GpuAdapterProbe.s_VendorFromPciId(0x1002) == GpuVendor.AMD
            assert GpuAdapterProbe.s_VendorFromPciId(0x1234) == GpuVendor.OTHER
            assert isinstance(GpuAdapterProbe().m_list_adapters(), tuple)
        except Exception:
            raise
        finally:
            pass

    def test_one_card_listed_twice_is_one_card(self) -> None:
        """The same slot is one card; another slot, or another name, is another card."""
        try:

            def card(name: str, bus: tuple[int, int, int] | None) -> GpuAdapterInfo:
                return GpuAdapterInfo(0, name, GpuVendor.NVIDIA, 8000, bus=bus)

            same = GpuAdapterProbe.s_IsSameCard
            assert same(card("A", (1, 0, 0)), card("A", (1, 0, 0)))
            assert not same(card("A", (1, 0, 0)), card("A", (2, 0, 0)))
            assert same(card("A", None), card("A", (2, 0, 0)))
            assert not same(card("A", None), card("B", None))
            # A virtual display (SuperDisplay) copies the card's name but has no slot.
            assert GpuBusLocator.s_ToSlot(0, 0xFFFF, 0xFFFF) is None
            real, twin, copy = card("A", (1, 0, 0)), card("A", (2, 0, 0)), card("A", None)
            assert GpuAdapterProbe.s_WithoutCopies([copy, real]) == (real,)
            assert GpuAdapterProbe.s_WithoutCopies([real, copy, twin]) == (real, twin)
        except Exception:
            raise
        finally:
            pass
