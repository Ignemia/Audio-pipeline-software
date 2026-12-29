"""LEFT-01: the voice goes on while the model that was loaded in the background takes over."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.denoise import DenoiseNode, DenoiseParamKeys
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory

GAIN = 0.5
FRAME = 240  # 5 ms, one period of the 200 Hz tone
MAX_EXTRA_STEP = 0.02


class TestEngineStart:
    """Scripted engine; the microphone plays before it is there."""

    @pytest.mark.parametrize("block", [480, 1024, 2048])
    def test_the_model_takes_over_without_a_hole(self, block: int) -> None:
        """Its delay used to be heard as silence, 60 to 93 ms long at these blocks."""
        try:
            parts = DenoiseHarness.s_Parts(
                FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=GAIN))
            )
            node = DenoiseNode(**parts)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            wet_only: dict[str, object] = {DenoiseParamKeys.LIMIT: DenoiseHarness.WET_ONLY_DB}
            assert node.m_apply_parameter_batch(wet_only).m_is_ok()
            times = np.arange(40 * block) / DenoiseHarness.RATE
            sound = (0.4 * np.sin(2.0 * np.pi * 200.0 * times)).astype(np.float32)
            before = DenoiseHarness.s_Run(node, sound[: 10 * block], block)
            np.testing.assert_array_equal(before, sound[: 10 * block])
            assert node.m_load_engine().m_is_ok()
            after = DenoiseHarness.s_Run(node, sound[10 * block :], block)
            count = after.shape[0] // FRAME
            peaks = np.max(np.abs(after[: count * FRAME].reshape(count, FRAME)), axis=1)
            delay = node.m_get_latency_samples()
            expected = GAIN * sound[-block - delay : -delay]
            np.testing.assert_allclose(after[-block:], expected, atol=1e-3)
            steps = np.abs(np.diff(np.concatenate((before[-1:], after))))
            assert float(np.max(steps)) < float(np.max(np.abs(np.diff(sound)))) + MAX_EXTRA_STEP
            # The two sounds may cancel for a moment in the blend, but there is no gap before it.
            assert float(np.min(peaks[: delay // FRAME])) > 0.35, peaks[: delay // FRAME]
        except Exception:
            raise
        finally:
            pass
