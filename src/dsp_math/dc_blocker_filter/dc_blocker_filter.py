"""First-order DC blocker."""

import math

import numpy as np
from scipy import signal

from src.dsp_core import DspBaseConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer


class DcBlockerFilter:
    """Reusable 1st-order Smith DC blocker maintaining float64 IIR state."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        cutoff_hz: float = DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ,
    ) -> None:
        """Initialize 1st-order DC blocker filter state."""
        try:
            self.__m_numerator: np.ndarray = np.zeros(2, dtype=np.float64)
            self.__m_denominator: np.ndarray = np.ones(2, dtype=np.float64)
            self.__m_filter_state: np.ndarray = np.zeros(1, dtype=np.float64)
            self.__m_dc_est: float = DspConstants.ZERO
            self.__m_scratch: np.ndarray = np.zeros(
                DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY, dtype=np.float64
            )
            if not self.m_configure(sample_rate=sample_rate, cutoff_hz=cutoff_hz):
                raise ValueError(f"Invalid rate {sample_rate} or cutoff {cutoff_hz} Hz")
        except Exception as exc:
            raise RuntimeError("Failed to initialize DcBlockerFilter") from exc
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        cutoff_hz: float = DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ,
    ) -> bool:
        """Compute float64 Smith DC-blocker coefficients for sample_rate and cutoff_hz."""
        try:
            rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            corner_hz = max(
                DspPrimitiveConstants.MIN_DC_HZ,
                min(DspPrimitiveConstants.MAX_DC_HZ, float(cutoff_hz)),
            )
            radius = math.exp(-DspConstants.TWO_PI * corner_hz / float(rate))
            k_gain = DspConstants.HALF * (DspConstants.UNITY + radius)
            self.__m_numerator[0] = k_gain
            self.__m_numerator[1] = -k_gain
            self.__m_denominator[0] = DspConstants.UNITY
            self.__m_denominator[1] = -radius
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_get_dc_estimate(self) -> float:
        """Return estimated removed DC offset from the most recent block."""
        try:
            return self.__m_dc_est
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out IIR delay register."""
        try:
            self.__m_filter_state.fill(DspConstants.ZERO)
            self.__m_dc_est = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray) -> int:
        """Filter src in float64 precision and store float32 output at the start of dst."""
        try:
            if src is None or dst is None:
                return 0
            frame_count = int(src.shape[0])
            if frame_count <= 0:
                return 0
            self.__m_scratch = ScratchBuffer.s_Ensure(self.__m_scratch, frame_count)
            work = self.__m_scratch[:frame_count]
            np.copyto(work, src)
            filtered, zf = signal.lfilter(
                self.__m_numerator, self.__m_denominator, work, zi=self.__m_filter_state
            )
            self.__m_filter_state[0] = float(zf[0])
            np.subtract(work, filtered, out=work)  # what was removed
            self.__m_dc_est = float(np.mean(work))
            np.copyto(dst[:frame_count], filtered, casting="unsafe")
            return frame_count
        except Exception as exc:
            raise RuntimeError("DcBlockerFilter.m_process_into failed") from exc
        finally:
            pass
