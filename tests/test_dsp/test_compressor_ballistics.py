"""Attack and release times of the compressor's gain smoother without auto release."""

import numpy as np

from src.dsp_nodes.compressor import CompressorBallisticsSmoother, CompressorConstants

RATE = 48000
ATTACK_MS = 1.0
RELEASE_MS = 100.0
STEP_DB = 12.0
HOLD_S = 1
ONE_TAU = float(1.0 - np.exp(-1.0))


class TestCompressorBallistics:
    """One step up and back down on the reduction and on the whisper boost."""

    @staticmethod
    def c_Samples(ms: float) -> int:
        """Samples in ms."""
        try:
            return round(ms * RATE / 1000.0)
        except Exception:
            raise
        finally:
            pass

    def test_times_without_auto_release(self) -> None:
        """Each envelope covers 63 % of its step in its own time, up and down."""
        try:
            hold = RATE * HOLD_S
            step = np.concatenate([np.full(hold, STEP_DB), np.zeros(hold)])
            reduction, boost = np.zeros_like(step), np.zeros_like(step)
            smoother = CompressorBallisticsSmoother(
                sample_rate=RATE,
                attack_ms=ATTACK_MS,
                release_ms=RELEASE_MS,
                auto_release=False,
            )
            assert smoother.m_smooth_into(step, step.copy(), reduction, boost, step.shape[0])

            rise = CompressorConstants.UPWARD_ATTACK_IN_MS
            fall = CompressorConstants.UPWARD_RELEASE_OUT_MS
            np.testing.assert_allclose(boost[self.c_Samples(rise) - 1], STEP_DB * ONE_TAU, 1e-2)
            np.testing.assert_allclose(
                boost[hold + self.c_Samples(fall) - 1], STEP_DB * (1.0 - ONE_TAU), 1e-2
            )
            np.testing.assert_allclose(
                reduction[self.c_Samples(ATTACK_MS) - 1], STEP_DB * ONE_TAU, 1e-2
            )
            # The attack smoother lags the release by about one attack time.
            released = hold + self.c_Samples(RELEASE_MS + ATTACK_MS) - 1
            np.testing.assert_allclose(reduction[released], STEP_DB * (1.0 - ONE_TAU), 2e-2)
        except Exception:
            raise
        finally:
            pass
