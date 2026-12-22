"""One graphics adapter as DirectML numbers it."""

from src.dsp_inference.enums import GpuVendor


class GpuAdapterInfo:
    """Index, name, vendor and dedicated memory of an adapter."""

    def __init__(self, index: int, name: str, vendor: GpuVendor, vram_mb: int) -> None:
        """Store the adapter facts."""
        try:
            self.m_index: int = index
            self.m_name: str = name
            self.m_vendor: GpuVendor = vendor
            self.m_vram_mb: int = vram_mb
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
