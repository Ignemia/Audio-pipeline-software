"""One graphics adapter as DirectML numbers it."""

from src.dsp_inference.enums import GpuVendor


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

    def m_to_dict(self) -> dict[str, object]:
        """API form."""
        try:
            return {
                "index": self.m_index,
                "name": self.m_name,
                "vendor": self.m_vendor.value,
                "vram_mb": self.m_vram_mb,
            }
        except Exception:
            return {}
        finally:
            pass
