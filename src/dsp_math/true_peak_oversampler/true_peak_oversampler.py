"""Normative ITU-R BS.1770-4/5 4x polyphase True-Peak detector."""

import numpy as np
from scipy import signal

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer


class TruePeakOversampler:
    """Unmodified BS.1770-4 Table 3 48-tap 4-phase FIR + aligned |x[n - 6]| guard."""

    GROUP_DELAY_SAMPLES: int = 6
    NUM_PHASES: int = 4
    TAPS_PER_PHASE: int = 12

    PHASE_0_TAPS: tuple[float, ...] = (
        0.0017089843750,
        0.0109863281250,
        -0.0196533203125,
        0.0332031250000,
        -0.0594482421875,
        0.1373291015625,
        0.9721679687500,
        -0.1022949218750,
        0.0476074218750,
        -0.0266113281250,
        0.0148925781250,
        -0.0083007812500,
    )
    PHASE_1_TAPS: tuple[float, ...] = (
        -0.0291748046875,
        0.0292968750000,
        -0.0517578125000,
        0.0891113281250,
        -0.1665039062500,
        0.4650878906250,
        0.7797851562500,
        -0.2003173828125,
        0.1015625000000,
        -0.0582275390625,
        0.0330810546875,
        -0.0189208984375,
    )
    PHASE_2_TAPS: tuple[float, ...] = tuple(reversed(PHASE_1_TAPS))
    PHASE_3_TAPS: tuple[float, ...] = tuple(reversed(PHASE_0_TAPS))

    def __init__(
        self, capacity: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
    ) -> None:
        """Initialize 4-phase FIR filter states and scratch buffers."""
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_phases_f64: np.ndarray = np.array(
                [self.PHASE_0_TAPS, self.PHASE_1_TAPS, self.PHASE_2_TAPS, self.PHASE_3_TAPS],
                dtype=np.float64,
            )
            self.__m_unity_den: np.ndarray = np.array([DspConstants.UNITY], dtype=np.float64)
            self.__m_filter_state: np.ndarray = np.zeros(
                (self.NUM_PHASES, self.TAPS_PER_PHASE - 1), dtype=np.float64
            )
            self.__m_x_hist6: np.ndarray = np.zeros(self.GROUP_DELAY_SAMPLES, dtype=np.float64)
            self.__m_x_ext: np.ndarray = np.zeros(
                self.GROUP_DELAY_SAMPLES + self.__m_capacity, dtype=np.float64
            )
            self.__m_peak_f64: np.ndarray = np.zeros(self.__m_capacity, dtype=np.float64)
            self.__m_phase_out: np.ndarray = np.zeros(self.__m_capacity, dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("Failed to initialize TruePeakOversampler") from exc
        finally:
            pass

    def __m_ensure_scratch(self, count: int) -> bool:
        """Grow oversampler scratch buffers if count exceeds capacity."""
        try:
            cap = max(count, self.__m_capacity)
            self.__m_x_ext = ScratchBuffer.s_Ensure(
                self.__m_x_ext, self.GROUP_DELAY_SAMPLES + cap, fill=0.0
            )
            self.__m_peak_f64 = ScratchBuffer.s_Ensure(self.__m_peak_f64, cap, fill=0.0)
            self.__m_phase_out = ScratchBuffer.s_Ensure(self.__m_phase_out, cap, fill=0.0)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_detect_peaks_into(self, src: np.ndarray, out_peaks: np.ndarray, count: int) -> float:
        """Compute per-sample max(|x[n-6]|, |p0..p3[n]|) into out_peaks[:count]."""
        try:
            if src is None or out_peaks is None or count <= 0:
                return DspConstants.ZERO
            if not self.__m_ensure_scratch(count):
                raise RuntimeError("scratch buffers cannot be grown")
            group_delay = self.GROUP_DELAY_SAMPLES
            ext = self.__m_x_ext[: group_delay + count]
            peak_view = self.__m_peak_f64[:count]
            phase_view = self.__m_phase_out[:count]
            np.copyto(ext[:group_delay], self.__m_x_hist6)
            x_in = ext[group_delay : group_delay + count]
            np.copyto(x_in, src[:count], casting="unsafe")
            np.abs(ext[:count], out=peak_view)
            np.copyto(self.__m_x_hist6, ext[count : count + group_delay])
            for phase_idx in range(self.NUM_PHASES):
                interpolated, final_state = signal.lfilter(
                    self.__m_phases_f64[phase_idx],
                    self.__m_unity_den,
                    x_in,
                    zi=self.__m_filter_state[phase_idx],
                )
                self.__m_filter_state[phase_idx, :] = final_state
                np.abs(interpolated, out=phase_view)
                np.maximum(peak_view, phase_view, out=peak_view)
            np.copyto(out_peaks[:count], peak_view, casting="unsafe")
            return float(np.max(peak_view))
        except Exception as exc:
            raise RuntimeError("TruePeakOversampler.m_detect_peaks_into failed") from exc
        finally:
            pass

    def m_get_group_delay_samples(self) -> int:
        """Return integer-sample alignment group delay (6 samples)."""
        try:
            return self.GROUP_DELAY_SAMPLES
        except Exception:
            return self.GROUP_DELAY_SAMPLES
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear polyphase filter states and 6-sample integer history."""
        try:
            self.__m_filter_state.fill(DspConstants.ZERO)
            self.__m_x_hist6.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass
