"""ITU-R BS.1770-4 / BS.1770-5 Momentary K-weighting loudness meter (400 ms sliding MS).

References:
- [DP-1] ITU-R Recommendation BS.1770-4 / BS.1770-5 Tables 1-2 & calibration
- [DP-2] EBU R 128 / EBU Tech 3341 Momentary LUFS (400 ms window)
- [DP-3] B. De Man (2018), Evaluation of Implementations of the EBU R128 Loudness Measurement
- ``docs/dsp_research/dynamics_primitives.md``
"""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.biquad_sos_cascade import BiquadSosCascade
from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.unit_converter import DspUnitConverter


class KWeightingLoudnessMeter:
    """Arbitrary-rate bilinear K-weighting cascade + drift-free 400 ms int64 mean-square LUFS."""

    STAGE1_F0_HZ: float = 1681.974450955533
    STAGE1_GAIN_DB: float = 3.999843853973347
    STAGE1_Q: float = 0.7071752369554196
    STAGE1_VB_EXP: float = 0.4996667741545416
    STAGE2_F0_HZ: float = 38.13547087602444
    STAGE2_Q: float = 0.5003270373238773
    LUFS_OFFSET_DB: float = -0.691
    MOMENTARY_WINDOW_MS: float = 400.0
    TWO_COEFF: float = 2.0
    NEGATIVE_TWO_COEFF: float = -2.0
    ENERGY_SCALE: int = 1 << 30
    MAX_SQUARED_SAMPLE: float = 256.0
    MIN_LUFS_DB: float = DspPrimitiveConstants.DEFAULT_FLOOR_DB
    MAX_LUFS_DB: float = 24.0

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        capacity: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
    ) -> None:
        self._sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        self._capacity: int = max(1, int(capacity))
        self._cascade: BiquadSosCascade = BiquadSosCascade()
        self._kw_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float32)
        self._sq_f64: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._block_i64: np.ndarray = np.zeros(self._capacity, dtype=np.int64)
        self._ring_sq_i64: np.ndarray = np.empty(0, dtype=np.int64)
        self._win_samples: int = 1
        self._ring_pos: int = 0
        self._running_sum_i64: int = 0
        self._momentary_lufs: float = self.MIN_LUFS_DB
        self.configure(sample_rate)

    def _ensure_scratch(self, count: int) -> bool:
        cap = max(count, self._capacity)
        self._kw_buf = ScratchBuffer.ensure(self._kw_buf, cap, fill=0.0)
        self._sq_f64 = ScratchBuffer.ensure(self._sq_f64, cap, fill=0.0)
        self._block_i64 = ScratchBuffer.ensure(self._block_i64, cap, fill=0)
        return True

    def _build_k_weighting_sos(self, sample_rate: int) -> np.ndarray:
        half_two_pi = DspConstants.HALF * DspConstants.TWO_PI
        fs = float(sample_rate)
        k1 = math.tan(half_two_pi * self.STAGE1_F0_HZ / fs)
        vh = DspUnitConverter.db_to_linear(self.STAGE1_GAIN_DB)
        vb = math.pow(vh, self.STAGE1_VB_EXP)
        k1_sq = k1 * k1
        k1_q = k1 / self.STAGE1_Q
        a0_1 = DspConstants.UNITY + k1_q + k1_sq
        b0_1 = (vh + vb * k1_q + k1_sq) / a0_1
        b1_1 = self.TWO_COEFF * (k1_sq - vh) / a0_1
        b2_1 = (vh - vb * k1_q + k1_sq) / a0_1
        a1_1 = self.TWO_COEFF * (k1_sq - DspConstants.UNITY) / a0_1
        a2_1 = (DspConstants.UNITY - k1_q + k1_sq) / a0_1
        k2 = math.tan(half_two_pi * self.STAGE2_F0_HZ / fs)
        k2_sq = k2 * k2
        k2_q = k2 / self.STAGE2_Q
        a0_2 = DspConstants.UNITY + k2_q + k2_sq
        b0_2 = DspConstants.UNITY
        b1_2 = self.NEGATIVE_TWO_COEFF
        b2_2 = DspConstants.UNITY
        a1_2 = self.TWO_COEFF * (k2_sq - DspConstants.UNITY) / a0_2
        a2_2 = (DspConstants.UNITY - k2_q + k2_sq) / a0_2
        return np.array(
            [
                [b0_1, b1_1, b2_1, DspConstants.UNITY, a1_1, a2_1],
                [b0_2, b1_2, b2_2, DspConstants.UNITY, a1_2, a2_2],
            ],
            dtype=np.float64,
        )

    def configure(self, sample_rate: int) -> bool:
        """Compute bilinear K-weighting SOS for sample_rate and size 400 ms MS window."""
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, int)
            or sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return False
        self._sample_rate = sample_rate
        sos = self._build_k_weighting_sos(sample_rate)
        self._cascade.set_sos(sos)
        win_sec = self.MOMENTARY_WINDOW_MS / DspConstants.MS_PER_SEC
        self._win_samples = max(1, int(round(win_sec * float(sample_rate))))
        self._ring_sq_i64 = np.zeros(self._win_samples, dtype=np.int64)
        self._ensure_scratch(self._capacity)
        return self.reset()

    def process_block(self, samples: np.ndarray, count: int) -> float:
        """Filter samples[:count], update 400 ms int64 energy ring, and return Momentary LUFS."""
        if count <= 0:
            return self._momentary_lufs
        self._ensure_scratch(count)
        kw_view = self._kw_buf[:count]
        self._cascade.process_into(samples[:count], kw_view)
        sq_view = self._sq_f64[:count]
        blk_i64 = self._block_i64[:count]
        np.copyto(sq_view, kw_view, casting="unsafe")
        np.square(sq_view, out=sq_view)
        np.minimum(sq_view, self.MAX_SQUARED_SAMPLE, out=sq_view)
        np.multiply(sq_view, float(self.ENERGY_SCALE), out=sq_view)
        np.rint(sq_view, out=sq_view)
        np.copyto(blk_i64, sq_view, casting="unsafe")
        win = self._win_samples
        if count >= win:
            np.copyto(self._ring_sq_i64, blk_i64[count - win : count])
            self._running_sum_i64 = int(np.sum(self._ring_sq_i64, dtype=np.int64))
            self._ring_pos = 0
        else:
            pos = self._ring_pos
            first = min(count, win - pos)
            second = count - first
            old_sum = int(np.sum(self._ring_sq_i64[pos : pos + first], dtype=np.int64))
            if second > 0:
                old_sum += int(np.sum(self._ring_sq_i64[:second], dtype=np.int64))
            np.copyto(self._ring_sq_i64[pos : pos + first], blk_i64[:first])
            if second > 0:
                np.copyto(self._ring_sq_i64[:second], blk_i64[first:count])
            new_sum = int(np.sum(blk_i64, dtype=np.int64))
            self._running_sum_i64 = max(0, self._running_sum_i64 - old_sum + new_sum)
            self._ring_pos = (pos + count) % win
        denom = float(win) * float(self.ENERGY_SCALE)
        mean_sq = float(self._running_sum_i64) / denom
        if mean_sq <= DspPrimitiveConstants.EPSILON:
            self._momentary_lufs = self.MIN_LUFS_DB
        else:
            raw_lufs = (
                DspUnitConverter.power_ratio_to_db(
                    mean_sq, min_ratio=DspPrimitiveConstants.EPSILON
                )
                + self.LUFS_OFFSET_DB
            )
            self._momentary_lufs = max(self.MIN_LUFS_DB, min(self.MAX_LUFS_DB, raw_lufs))
        return self._momentary_lufs

    def get_momentary_lufs(self) -> float:
        """Return latest Momentary LUFS readout."""
        return self._momentary_lufs

    def reset(self) -> bool:
        """Reset K-weighting DF2T states, energy ring, and momentary readout."""
        self._cascade.reset()
        if self._ring_sq_i64.shape[0] > 0:
            self._ring_sq_i64.fill(0)
        self._ring_pos = 0
        self._running_sum_i64 = 0
        self._momentary_lufs = self.MIN_LUFS_DB
        return True
