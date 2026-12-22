"""The 5 ms raised-cosine crossfade between two monitor selections."""

import numpy as np

from src.dsp_graph import AuditionConstants
from src.dsp_math import FadeCurve, ParametricCrossfader


class TestCrossfadeMixer:
    """Verifies exact 240-sample raised-cosine fade across multiple 128-sample blocks."""

    def test_raised_cosine_multi_block_continuity_zero_click(self) -> None:
        """Verify multi-block raised-cosine fade progresses smoothly with no discontinuity."""
        try:
            mixer = ParametricCrossfader(
                48000, AuditionConstants.CROSSFADE_MS, 128, FadeCurve.RAISED_COSINE
            )
            assert mixer.m_get_fade_length() == 240
            assert mixer.m_is_active() is False

            prev_sig = np.full(128, -0.5, dtype=np.float32)
            next_sig = np.full(128, +0.5, dtype=np.float32)
            out1 = np.zeros(128, dtype=np.float32)
            out2 = np.zeros(128, dtype=np.float32)
            out3 = np.zeros(128, dtype=np.float32)

            assert mixer.m_start() is True
            assert mixer.m_blend_into(prev_sig, next_sig, out1, 128) == 112
            assert mixer.m_is_active() is True
            assert mixer.m_blend_into(prev_sig, next_sig, out2, 128) == 0
            assert mixer.m_is_active() is False
            assert mixer.m_blend_into(prev_sig, next_sig, out3, 128) == 0

            combined = np.concatenate((out1, out2, out3))
            assert abs(float(combined[0]) - (-0.5)) < 1e-5
            assert abs(float(combined[239]) - 0.5) < 1e-5
            assert abs(float(combined[240]) - 0.5) < 1e-5
            angle = np.pi * np.arange(240) / 239.0
            assert np.allclose(combined[:240], -0.5 * np.cos(angle), atol=1e-6)
            diffs = np.diff(combined)
            assert np.all(diffs >= -1e-6)
            assert float(np.max(diffs)) < 0.01
        except Exception:
            raise
        finally:
            pass
