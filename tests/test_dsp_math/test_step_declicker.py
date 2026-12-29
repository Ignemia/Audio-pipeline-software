"""StepDeclicker: a jump becomes a decaying offset, on its own without a mix."""

import numpy as np

from src.dsp_math import StepDeclicker

FADE = 100
BLOCK = 64


class TestStepDeclicker:
    """A signal that was -0.5 jumps to +0.5."""

    @staticmethod
    def c_Run(declicker: StepDeclicker, blocks: int) -> np.ndarray:
        """Pass constant +0.5 blocks through the declicker and return them joined."""
        try:
            parts = []
            for _ in range(blocks):
                out = np.full(BLOCK, 0.5, dtype=np.float32)
                assert declicker.m_apply(out, 0, BLOCK)
                parts.append(out)
            return np.concatenate(parts)
        except Exception:
            raise
        finally:
            pass

    def test_a_held_step_decays_over_the_fade(self) -> None:
        """The first sample continues the held one, then the offset shrinks linearly."""
        try:
            declicker = StepDeclicker()
            assert declicker.m_configure(FADE)
            assert declicker.m_ensure(BLOCK)
            assert declicker.m_hold(-0.5)
            out = self.c_Run(declicker, 3)
            share = np.minimum(np.arange(3 * BLOCK) / FADE, 1.0)
            np.testing.assert_allclose(out, -0.5 + share, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_without_a_request_the_signal_is_untouched(self) -> None:
        """Nothing to join, also after a reset dropped a pending request."""
        try:
            declicker = StepDeclicker()
            assert declicker.m_configure(FADE)
            assert declicker.m_ensure(BLOCK)
            assert declicker.m_request()
            assert declicker.m_reset()
            np.testing.assert_array_equal(self.c_Run(declicker, 2), 0.5)
        except Exception:
            raise
        finally:
            pass
