"""Offline rendering of AI Denoise loads its model before the first block."""

import numpy as np

from src.dsp_cli import AudioClip, OfflineBlockRenderer
from src.dsp_nodes.denoise import DenoiseNode
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class TestDenoiseOffline:
    """Scripted engine, no model."""

    def test_render_uses_the_loaded_model(self) -> None:
        """A model with gain 0.25 is heard from the start of the file, after its delay."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=0.25))
            clip = AudioClip(48000, [np.full(48000, 0.4, np.float32)])
            node = DenoiseNode(**DenoiseHarness.s_Parts(factory))
            result = OfflineBlockRenderer.s_Render(lambda: node, clip, None, 480)
            assert result.m_is_ok(), result.m_get_message()
            data = result.m_get_data()
            assert data is not None
            delay = node.m_get_latency_samples()
            assert 0 < delay < 48000 // 4
            # A quarter of 0.4, plus the little of the microphone the default strength leaves in.
            np.testing.assert_allclose(data.m_clip.m_channels[0][delay:], 0.1, atol=0.02)
        except Exception:
            raise
        finally:
            pass
