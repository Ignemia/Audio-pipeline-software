"""ProgramReleaseEnvelope: instant way down, fast and slow way back."""

import numpy as np
import pytest

from src.dsp_math import ProgramReleaseEnvelope

FAST = 0.9
COUNT = 40


class TestProgramReleaseEnvelope:
    """A peak needs 10 dB of reduction for the first samples only."""

    @staticmethod
    def c_Run(hold: int, has_slow_stage: bool) -> np.ndarray:
        """Return the envelope of a -10 dB target of hold samples, then 0 dB."""
        try:
            envelope = ProgramReleaseEnvelope()
            assert envelope.m_configure(
                fast_coeff=FAST, slow_decay_coeff=0.99, slow_charge_coeff=0.95
            )
            target = np.zeros(hold + COUNT)
            target[:hold] = -10.0
            out = np.zeros_like(target)
            assert envelope.m_process_into(target, out, target.size, has_slow_stage)
            return out[hold:]
        except Exception:
            raise
        finally:
            pass

    def test_one_stage_decays_by_its_coefficient(self) -> None:
        """Each sample after the peak keeps the same share of the reduction."""
        try:
            expected = -10.0 * FAST ** np.arange(1, COUNT + 1)
            np.testing.assert_allclose(self.c_Run(3, False), expected, rtol=1e-12)
        except Exception:
            raise
        finally:
            pass

    def test_the_slow_stage_holds_the_reduction_longer(self) -> None:
        """The deeper of both stages is the envelope."""
        try:
            assert self.c_Run(1, True)[-1] < self.c_Run(1, False)[-1] < 0.0
        except Exception:
            raise
        finally:
            pass

    def test_blocks_continue_and_reset_returns_to_zero(self) -> None:
        """Split blocks give the same samples; a reset forgets the reduction."""
        try:
            envelope = ProgramReleaseEnvelope()
            envelope.m_configure(fast_coeff=FAST, slow_decay_coeff=0.0, slow_charge_coeff=0.0)
            out = np.zeros(2)
            assert envelope.m_process_into(np.array([-10.0, 0.0]), out, 2, False)
            assert envelope.m_process_into(np.zeros(2), out, 1, False)
            assert out[0] == pytest.approx(-10.0 * FAST * FAST)
            assert envelope.m_reset()
            assert envelope.m_process_into(np.zeros(2), out, 1, False) and out[0] == 0.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("coeff", [-0.1, 1.0, float("nan")])
    def test_an_unstable_coefficient_is_refused(self, coeff: float) -> None:
        """Such a value would never release, or grow."""
        try:
            assert not ProgramReleaseEnvelope().m_configure(
                fast_coeff=coeff, slow_decay_coeff=0.0, slow_charge_coeff=0.0
            )
        except Exception:
            raise
        finally:
            pass
