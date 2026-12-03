"""Normative ITU-R BS.1770-4/5 4x polyphase True-Peak detector with base-sample guard.

References:
- [DP-1] ITU-R Recommendation BS.1770-4 / BS.1770-5 Annex 2 Table 3
- [DP-2] EBU Tech 3341 (0..20 kHz tolerance [-0.4, +0.2] dBTP)
- ``docs/dsp_research/dynamics_primitives.md``
"""

import numpy as np
from scipy import signal

from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants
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

    def __init__(self, capacity: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY) -> None:
        self._capacity: int = max(1, int(capacity))
        self._phases_f64: np.ndarray = np.array(
            [self.PHASE_0_TAPS, self.PHASE_1_TAPS, self.PHASE_2_TAPS, self.PHASE_3_TAPS],
            dtype=np.float64,
        )
        self._unity_den: np.ndarray = np.array([DspConstants.UNITY], dtype=np.float64)
        self._zi: np.ndarray = np.zeros(
            (self.NUM_PHASES, self.TAPS_PER_PHASE - 1), dtype=np.float64
        )
        self._x_hist6: np.ndarray = np.zeros(self.GROUP_DELAY_SAMPLES, dtype=np.float64)
        self._x_ext: np.ndarray = np.zeros(
            self.GROUP_DELAY_SAMPLES + self._capacity, dtype=np.float64
        )
        self._peak_f64: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._phase_out: np.ndarray = np.zeros(self._capacity, dtype=np.float64)

    def _ensure_scratch(self, count: int) -> bool:
        cap = max(count, self._capacity)
        self._x_ext = ScratchBuffer.ensure(
            self._x_ext, self.GROUP_DELAY_SAMPLES + cap, fill=0.0
        )
        self._peak_f64 = ScratchBuffer.ensure(self._peak_f64, cap, fill=0.0)
        self._phase_out = ScratchBuffer.ensure(self._phase_out, cap, fill=0.0)
        return True

    def detect_peaks_into(self, src: np.ndarray, out_peaks: np.ndarray, count: int) -> float:
        """Compute per-sample max(|x[n-6]|, |p0..p3[n]|) into out_peaks[:count]; return max."""
        if count <= 0:
            return DspConstants.ZERO
        self._ensure_scratch(count)
        gd = self.GROUP_DELAY_SAMPLES
        ext = self._x_ext[: gd + count]
        peak_view = self._peak_f64[:count]
        phase_view = self._phase_out[:count]
        np.copyto(ext[:gd], self._x_hist6)
        x_in = ext[gd : gd + count]
        np.copyto(x_in, src[:count], casting="unsafe")
        np.abs(ext[:count], out=peak_view)
        np.copyto(self._x_hist6, ext[count : count + gd])
        for phase_idx in range(self.NUM_PHASES):
            y, zf = signal.lfilter(
                self._phases_f64[phase_idx],
                self._unity_den,
                x_in,
                zi=self._zi[phase_idx],
            )
            self._zi[phase_idx, :] = zf
            np.abs(y, out=phase_view)
            np.maximum(peak_view, phase_view, out=peak_view)
        np.copyto(out_peaks[:count], peak_view, casting="unsafe")
        return float(np.max(peak_view))

    def get_group_delay_samples(self) -> int:
        """Return integer-sample alignment group delay (6 samples)."""
        return self.GROUP_DELAY_SAMPLES

    def reset(self) -> bool:
        """Clear polyphase filter states and 6-sample integer history."""
        self._zi.fill(DspConstants.ZERO)
        self._x_hist6.fill(DspConstants.ZERO)
        return True
