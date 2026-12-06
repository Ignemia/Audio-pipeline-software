"""Unit tests for 5 ms cosine CrossfadeMixer."""

import numpy as np

from src.dsp_graph import CrossfadeMixer


class TestCrossfadeMixer:
    """Verifies exact 240-sample raised-cosine fade across multiple 128-sample blocks."""

    def test_raised_cosine_multi_block_continuity_zero_click(self) -> None:
        """Verify multi-block raised-cosine fade progresses smoothly with no discontinuity."""
        try:
            mixer = CrossfadeMixer(sample_rate=48000, crossfade_ms=5.0)
            assert mixer.m_get_fade_length() == 240
            assert mixer.m_is_transitioning() is False

            prev_sig = np.full(128, -0.5, dtype=np.float32)
            next_sig = np.full(128, +0.5, dtype=np.float32)
            out1 = np.zeros(128, dtype=np.float32)
            out2 = np.zeros(128, dtype=np.float32)
            out3 = np.zeros(128, dtype=np.float32)

            assert mixer.m_trigger_transition() is True
            assert mixer.m_blend(prev_sig, next_sig, out1) is True
            assert mixer.m_is_transitioning() is True
            assert mixer.m_blend(prev_sig, next_sig, out2) is True
            assert mixer.m_is_transitioning() is False
            assert mixer.m_blend(prev_sig, next_sig, out3) is False

            combined = np.concatenate((out1, out2, out3))
            assert abs(float(combined[0]) - (-0.5)) < 1e-5
            assert abs(float(combined[239]) - 0.5) < 1e-5
            assert abs(float(combined[240]) - 0.5) < 1e-5
            diffs = np.diff(combined)
            assert np.all(diffs >= -1e-6)
            assert float(np.max(diffs)) < 0.01
        except Exception:
            raise
        finally:
            pass
