"""InferenceDeviceCatalog: stable names, the card of the game, NVIDIA's numbering (16-004)."""

from src.dsp_inference import GpuVendor, InferenceDevice, InferenceDeviceCatalog, NpuProbe
from tests.support.stub_device_catalog import StubDeviceCatalog


class TestInferenceDeviceCatalog:
    """Scripted cards only."""

    def test_two_equal_cards_are_two_devices(self) -> None:
        """T-16004-02: they are told apart by their slot, whatever order Windows lists them in."""
        try:
            card = StubDeviceCatalog.s_Card
            name = "NVIDIA GeForce RTX 3060"
            near = card(0, name, GpuVendor.NVIDIA, 12000, 1)
            far = card(1, name, GpuVendor.NVIDIA, 12000, 7)
            swapped = (
                card(0, name, GpuVendor.NVIDIA, 12000, 7),
                card(1, name, GpuVendor.NVIDIA, 12000, 1),
            )
            listed = StubDeviceCatalog((near, far)).m_list()[1:]
            assert len({item.m_key for item in listed}) == 2
            assert [item.m_name for item in listed] == [f"{name} (1)", f"{name} (2)"]
            for item in listed:
                found = StubDeviceCatalog(swapped).m_find(item.m_key)
                assert found is not None and found.m_index == 1 - item.m_index
                assert found.m_cuda_index == item.m_cuda_index
        except Exception:
            raise
        finally:
            pass

    def test_new_card_keeps_saved_choices(self) -> None:
        """T-16004-03: adding a card in front does not redirect the saved one."""
        try:
            card = StubDeviceCatalog.s_Card
            old = card(0, "AMD Radeon RX 7600", GpuVendor.AMD, 8000, 3)
            key = StubDeviceCatalog((old,)).m_list()[1].m_key
            moved = card(1, "AMD Radeon RX 7600", GpuVendor.AMD, 8000, 4)
            new = card(0, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000, 1)
            found = StubDeviceCatalog((new, moved)).m_find(key)
            assert found is not None and found.m_name == old.m_name and found.m_index == 1
            assert StubDeviceCatalog((new,)).m_find(key) is None
        except Exception:
            raise
        finally:
            pass

    def test_card_of_the_game(self) -> None:
        """First separate card; on a laptop the strongest; never a professional card."""
        try:
            card = StubDeviceCatalog.s_Card
            game = InferenceDeviceCatalog.s_GameCard
            built_in = card(0, "Intel(R) UHD Graphics", GpuVendor.INTEL, 128)
            fast = card(1, "NVIDIA GeForce RTX 4060 Laptop GPU", GpuVendor.NVIDIA, 8000)
            work = card(0, "NVIDIA RTX A2000", GpuVendor.NVIDIA, 6000)
            assert game((built_in, fast)) is fast
            assert game((work, fast)) is fast
            assert game((work,)) is None and game(()) is None
        except Exception:
            raise
        finally:
            pass

    def test_cuda_number_follows_the_slots(self) -> None:
        """NVIDIA counts only its own cards in slot order; an unknown slot gives -1."""
        try:
            card = StubDeviceCatalog.s_Card
            amd = card(0, "AMD Radeon RX 7600", GpuVendor.AMD, 8000, 1)
            late = card(1, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000, 9)
            early = card(2, "NVIDIA GeForce RTX 3060", GpuVendor.NVIDIA, 12000, 2)
            number = InferenceDeviceCatalog.s_CudaIndex
            cards = (amd, late, early)
            assert [number(item, cards) for item in cards] == [-1, 1, 0]
            hidden = card(3, "NVIDIA GeForce GTX 1650", GpuVendor.NVIDIA, 4000)
            assert number(late, (*cards, hidden)) == -1
        except Exception:
            raise
        finally:
            pass

    def test_npu_only_when_a_model_can_run_on_it(self) -> None:
        """Intel Core Ultra 200 and newer; not the first Core Ultra and not other makers."""
        try:
            name, _ = StubDeviceCatalog.INTEL_NPU
            for hardware, expected in (
                ("PCI\\VEN_8086&DEV_AD1D", name),
                ("PCI\\VEN_8086&DEV_7D1D", ""),
                ("PCI\\VEN_1022&DEV_17F0", ""),
            ):
                assert NpuProbe(lambda h=hardware: ((name, h),)).m_find_name() == expected
            devices = StubDeviceCatalog(npus=(StubDeviceCatalog.INTEL_NPU,)).m_list()
            assert [item.m_kind for item in devices] == [InferenceDevice.CPU, InferenceDevice.NPU]
            assert devices[1].m_is_untried() and not devices[1].m_is_graphics()
        except Exception:
            raise
        finally:
            pass

    def test_mac_has_two_devices(self) -> None:
        """The graphics part of a Mac is one device and is marked as not tried."""
        try:
            devices = StubDeviceCatalog(is_apple=True).m_list()
            assert [item.m_key for item in devices] == ["cpu", "apple"]
            assert devices[1].m_to_dict()["untried"] is True
        except Exception:
            raise
        finally:
            pass
