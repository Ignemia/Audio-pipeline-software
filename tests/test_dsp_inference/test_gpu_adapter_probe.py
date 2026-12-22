"""GpuAdapterProbe: vendor mapping, best-adapter choice and safe behaviour off Windows (M16)."""

from src.dsp_inference import GpuAdapterInfo, GpuAdapterProbe, GpuVendor
from src.dsp_nodes.denoise import DenoiseGpuTier, DenoiseHardwareAdvisor
from tests.support.stub_gpu_adapter_probe import StubGpuAdapterProbe


class TestGpuAdapterProbe:
    """Hardware detection drives which model the app recommends."""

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

    def test_tiers_follow_the_card_names(self) -> None:
        """RTX 5060 is medium, 5060 Ti and RX 9070 XT are high, laptops and tiny GPUs are not."""
        try:
            cases = (
                ("NVIDIA GeForce RTX 5060", GpuVendor.NVIDIA, 8000, DenoiseGpuTier.MEDIUM),
                ("NVIDIA GeForce RTX 5060 Ti", GpuVendor.NVIDIA, 8000, DenoiseGpuTier.HIGH_NVIDIA),
                ("AMD Radeon RX 9060", GpuVendor.AMD, 8000, DenoiseGpuTier.MEDIUM),
                ("AMD Radeon RX 9070 XT", GpuVendor.AMD, 16000, DenoiseGpuTier.HIGH),
                (
                    "NVIDIA GeForce RTX 4080 Laptop GPU",
                    GpuVendor.NVIDIA,
                    12000,
                    DenoiseGpuTier.MEDIUM,
                ),
                ("AMD Radeon(TM) Graphics", GpuVendor.AMD, 2000, DenoiseGpuTier.ENTRY),
            )
            for name, vendor, memory, tier in cases:
                adapter = GpuAdapterInfo(0, name, vendor, memory)
                assert DenoiseHardwareAdvisor.s_Tier(adapter) == tier, name
            assert DenoiseHardwareAdvisor.s_Tier(None) == DenoiseGpuTier.NONE
        except Exception:
            raise
        finally:
            pass
