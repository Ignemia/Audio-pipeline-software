"""Adapter probe returning a scripted adapter list."""

from src.dsp_inference import GpuAdapterInfo, GpuAdapterProbe


class StubGpuAdapterProbe(GpuAdapterProbe):
    """Replaces DXGI with fixed adapters."""

    def __init__(self, adapters: tuple[GpuAdapterInfo, ...]) -> None:
        """Keep the list."""
        try:
            super().__init__()
            self.m_adapters: tuple[GpuAdapterInfo, ...] = adapters
        except Exception:
            raise
        finally:
            pass

    def m_list_adapters(self) -> tuple[GpuAdapterInfo, ...]:
        """Return the scripted adapters."""
        try:
            return self.m_adapters
        except Exception:
            raise
        finally:
            pass
