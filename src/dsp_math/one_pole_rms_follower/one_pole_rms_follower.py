"""One-pole running mean square of successive blocks."""

import numpy as np
from scipy import signal

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.scratch_buffer import ScratchBuffer


class OnePoleRmsFollower:
    """Smoothed signal power per sample; the state carries over from block to block."""

    def __init__(self, capacity: int, square_type: type = np.float32) -> None:
        """Start silent, unsmoothed until configured, with work space for capacity samples.

        square_type is the precision the samples are squared in; the smoothing is float64.
        """
        try:
            self.__m_square_type: type = square_type
            self.__m_numerator: np.ndarray = np.array([DspConstants.UNITY], dtype=np.float64)
            self.__m_denominator: np.ndarray = np.array(
                [DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64
            )
            self.__m_state: np.ndarray = np.zeros(1, dtype=np.float64)
            self.__m_square: np.ndarray = np.zeros(capacity, dtype=np.float64)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing OnePoleRmsFollower: {exc}") from exc
        finally:
            pass

    def m_configure(self, window_ms: float, sample_rate: int) -> bool:
        """Set the time constant of the smoothing."""
        try:
            alpha = DspUnitConverter.s_TimeMsToCoeff(window_ms, sample_rate)
            self.__m_numerator[0] = DspConstants.UNITY - alpha
            self.__m_denominator[1] = -alpha
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the power of earlier blocks."""
        try:
            self.__m_state.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_follow(self, samples: np.ndarray) -> np.ndarray:
        """Return the smoothed power at every sample of the block."""
        try:
            count = int(samples.shape[0])
            self.__m_square = ScratchBuffer.s_Ensure(self.__m_square, count)
            square = self.__m_square[:count]
            np.multiply(
                samples, samples, out=square, casting="unsafe", dtype=self.__m_square_type
            )
            power, final_state = signal.lfilter(
                self.__m_numerator, self.__m_denominator, square, zi=self.__m_state
            )
            self.__m_state[0] = float(final_state[0])
            return power
        except Exception as exc:
            raise RuntimeError(f"OnePoleRmsFollower failed: {exc}") from exc
        finally:
            pass
