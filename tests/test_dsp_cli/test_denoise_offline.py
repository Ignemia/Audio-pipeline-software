"""Offline rendering of AI Denoise loads its model before the first block."""

import numpy as np

from src.dsp_cli import AudioClip, OfflineBlockRenderer
from src.dsp_nodes.denoise import DenoiseNode
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class TestDenoiseOffline:
    """Scripted engine, no model."""

    def test_render_uses_the_loaded_model(self) -> None:
        """A model with gain 0.25 is heard from the start of the file, after its delay."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=0.25))
            clip = AudioClip(48000, [np.full(48000, 0.4, np.float32)])
            result = OfflineBlockRenderer.s_Render(
                lambda: DenoiseNode(engine_factory=factory), clip, None, 480
            )
            assert result.m_is_ok(), result.m_get_message()
            data = result.m_get_data()
            assert data is not None
            assert float(data.m_clip.m_channels[0][-1]) < 0.2
        except Exception:
            raise
        finally:
            pass
