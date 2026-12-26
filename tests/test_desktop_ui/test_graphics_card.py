"""The card that draws is chosen by its name and is never the emulated one."""

import pytest

from src.dsp_inference import GpuAdapterInfo, GpuVendor
from tools.desktop_ui.graphics_card import GraphicsCard


class TestGraphicsCard:
    """Made-up computers."""

    AMD: GpuAdapterInfo = GpuAdapterInfo(0, "AMD Radeon(TM) Graphics", GpuVendor.AMD, 512, "a")
    NVIDIA: GpuAdapterInfo = GpuAdapterInfo(
        1, "NVIDIA GeForce RTX 4070 Ti", GpuVendor.NVIDIA, 12000, "b")

    def test_by_name(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """NVIDIA first; another one when it is asked for; an unknown name means the usual one."""
        try:
            monkeypatch.setattr(GraphicsCard, "s_Cards", lambda: (self.AMD, self.NVIDIA))
            assert GraphicsCard.s_Choose() is self.NVIDIA
            assert GraphicsCard.s_Choose("radeon") is self.AMD
            assert GraphicsCard.s_Choose("Voodoo") is self.NVIDIA
            monkeypatch.setattr(GraphicsCard, "s_Cards", lambda: (self.AMD,))
            assert GraphicsCard.s_Choose() is self.AMD
        except Exception:
            raise
        finally:
            pass

    def test_never_software(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The emulated card is not listed; without another one nothing is drawn."""
        try:
            assert not any("Basic Render" in card.m_name for card in GraphicsCard.s_Cards())
            monkeypatch.setattr(GraphicsCard, "s_Cards", lambda: ())
            for wanted in ("", "Microsoft Basic Render Driver"):
                with pytest.raises(RuntimeError, match="only the processor"):
                    GraphicsCard.s_Choose(wanted)
        except Exception:
            raise
        finally:
            pass
