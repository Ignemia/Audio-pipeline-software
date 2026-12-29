"""One graphics adapter as DirectML numbers it."""

from src.dsp_inference.enums import GpuVendor
from src.dsp_inference.inference_constants import InferenceConstants


class GpuAdapterInfo:
    """Index, name, vendor and memory of an adapter, plus what tells it from the others."""

    def __init__(
        self,
        index: int,
        name: str,
        vendor: GpuVendor,
        vram_mb: int,
        model_key: str = "",
        bus: tuple[int, int, int] | None = None,
    ) -> None:
        """model_key is equal for equal cards; bus is the slot, None when unknown."""
        try:
            self.m_index: int = index
            self.m_name: str = name
            self.m_vendor: GpuVendor = vendor
            self.m_vram_mb: int = vram_mb
            self.m_model_key: str = model_key or "-".join(name.lower().split())
            self.m_bus: tuple[int, int, int] | None = bus
        except Exception as exc:
            raise RuntimeError("Failed to initialize GpuAdapterInfo") from exc
        finally:
            pass

    @staticmethod
    def s_IsSeparateMemory(memory_mb: int) -> bool:
        """Return True for the memory of a separate card; built-in graphics report less."""
        try:
            return memory_mb >= InferenceConstants.SEPARATE_CARD_MB
        except Exception:
            return False
        finally:
            pass

    def m_is_separate_card(self) -> bool:
        """Return True for a separate card, False for built-in graphics."""
        try:
            return GpuAdapterInfo.s_IsSeparateMemory(self.m_vram_mb)
        except Exception:
            return False
        finally:
            pass
