"""GpuAdapterProbe: vendor mapping, copies of a card and safe behaviour off Windows (M16)."""

from src.dsp_inference import (
    GpuAdapterInfo,
    GpuAdapterProbe,
    GpuVendor,
    InferenceConstants,
)
from src.dsp_inference.gpu_bus_locator import GpuBusLocator


class TestGpuAdapterProbe:
    """Hardware detection drives which devices the app offers."""

    def test_vendors_and_listing(self) -> None:
        """Known PCI ids map to their vendor; every listed card is fully described."""
        try:
            assert GpuAdapterProbe.c_VendorFromPciId(0x10DE) == GpuVendor.NVIDIA
            assert GpuAdapterProbe.c_VendorFromPciId(0x1002) == GpuVendor.AMD
            assert GpuAdapterProbe.c_VendorFromPciId(0x1234) == GpuVendor.OTHER
            cards = GpuAdapterProbe().m_list_adapters()  # none without a graphics card
            assert len({card.m_index for card in cards}) == len(cards)
            for card in cards:
                assert 0 <= card.m_index < InferenceConstants.DXGI_MAX_ADAPTERS
                assert card.m_name and card.m_name == card.m_name.strip()
                assert isinstance(card.m_vendor, GpuVendor) and card.m_vram_mb >= 0
                vendor = int(card.m_model_key.split("-")[0], 16)
                assert GpuAdapterProbe.c_VendorFromPciId(vendor) == card.m_vendor
                assert vendor != InferenceConstants.PCI_VENDOR_MICROSOFT
        except Exception:
            raise
        finally:
            pass

    def test_one_card_listed_twice_is_one_card(self) -> None:
        """The same slot is one card; another slot, or another name, is another card."""
        try:

            def card(name: str, bus: tuple[int, int, int] | None) -> GpuAdapterInfo:
                """Return an NVIDIA card with this name in this slot."""
                return GpuAdapterInfo(0, name, GpuVendor.NVIDIA, 8000, bus=bus)

            same = GpuAdapterProbe.c_IsSameCard
            assert same(card("A", (1, 0, 0)), card("A", (1, 0, 0)))
            assert not same(card("A", (1, 0, 0)), card("A", (2, 0, 0)))
            assert same(card("A", None), card("A", (2, 0, 0)))
            assert not same(card("A", None), card("B", None))
            # A virtual display (SuperDisplay) copies the card's name but has no slot.
            assert GpuBusLocator.c_ToSlot(0, 0xFFFF, 0xFFFF) is None
            real, twin, copy = card("A", (1, 0, 0)), card("A", (2, 0, 0)), card("A", None)
            assert GpuAdapterProbe.c_WithoutCopies([copy, real]) == (real,)
            assert GpuAdapterProbe.c_WithoutCopies([real, copy, twin]) == (real, twin)
        except Exception:
            raise
        finally:
            pass
