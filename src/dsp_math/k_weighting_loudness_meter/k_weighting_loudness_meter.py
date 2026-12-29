"""ITU-R BS.1770-4/5 Momentary K-weighting loudness meter (400 ms sliding MS)."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.biquad_sos_cascade import BiquadSosCascade
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.sample_sanitizer import SampleSanitizer
from src.dsp_math.scratch_buffer import ScratchBuffer


class KWeightingLoudnessMeter:
    """Arbitrary-rate bilinear K-weighting cascade + 400 ms int64 mean-square LUFS."""

    STAGE1_F0_HZ: float = 1681.974450955533
    STAGE1_GAIN_DB: float = 3.999843853973347
    STAGE1_Q: float = 0.7071752369554196
    STAGE1_VB_EXP: float = 0.4996667741545416
    STAGE2_F0_HZ: float = 38.13547087602444
    STAGE2_Q: float = 0.5003270373238773
    LUFS_OFFSET_DB: float = -0.691
    MOMENTARY_WINDOW_MS: float = 400.0
    ENERGY_SCALE: int = 1 << 30
    MAX_SQUARED_SAMPLE: float = 256.0
    MIN_LUFS_DB: float = DspPrimitiveConstants.DEFAULT_FLOOR_DB
    MAX_LUFS_DB: float = 24.0

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Initialize K-weighting cascade and 400 ms energy ring."""
        try:
            capacity = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
            self.__m_cascade: BiquadSosCascade = BiquadSosCascade()
            self.__m_kw_buf: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_sq_f64: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.__m_block_i64: np.ndarray = np.zeros(capacity, dtype=np.int64)
            self.__m_ring_sq_i64: np.ndarray = np.empty(0, dtype=np.int64)
            self.__m_win_samples: int = 1
            self.__m_ring_pos: int = 0
            self.__m_running_sum_i64: int = 0
            self.__m_momentary_lufs: float = self.MIN_LUFS_DB
            if not self.m_configure(sample_rate):
                raise ValueError(f"Unsupported sample rate {sample_rate}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize KWeightingLoudnessMeter") from exc
        finally:
            pass

    def __m_ensure_scratch(self, count: int) -> bool:
        """Ensure scratch buffers cover count samples."""
        try:
            cap = max(count, DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY)
            self.__m_kw_buf = ScratchBuffer.s_Ensure(self.__m_kw_buf, cap, fill=0.0)
            self.__m_sq_f64 = ScratchBuffer.s_Ensure(self.__m_sq_f64, cap, fill=0.0)
            self.__m_block_i64 = ScratchBuffer.s_Ensure(self.__m_block_i64, cap, fill=0)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_BuildKWeightingSos(sample_rate: int) -> np.ndarray:
        """Compute bilinear K-weighting SOS matrix for sample_rate."""
        try:
            # BS.1770 bilinear names: fs = rate, k1/k2 = tan(pi * f0 / fs) of stage 1 and 2,
            # vh/vb = high and band gain of the stage 1 shelf.
            fs = float(sample_rate)
            k1 = math.tan(math.pi * KWeightingLoudnessMeter.STAGE1_F0_HZ / fs)
            vh = DspUnitConverter.s_DbToLinear(KWeightingLoudnessMeter.STAGE1_GAIN_DB)
            vb = math.pow(vh, KWeightingLoudnessMeter.STAGE1_VB_EXP)
            k1_sq = k1 * k1
            k1_q = k1 / KWeightingLoudnessMeter.STAGE1_Q
            a0_1 = DspConstants.UNITY + k1_q + k1_sq
            b0_1 = (vh + vb * k1_q + k1_sq) / a0_1
            b1_1 = 2.0 * (k1_sq - vh) / a0_1
            b2_1 = (vh - vb * k1_q + k1_sq) / a0_1
            a1_1 = 2.0 * (k1_sq - DspConstants.UNITY) / a0_1
            a2_1 = (DspConstants.UNITY - k1_q + k1_sq) / a0_1
            k2 = math.tan(math.pi * KWeightingLoudnessMeter.STAGE2_F0_HZ / fs)
            k2_sq = k2 * k2
            k2_q = k2 / KWeightingLoudnessMeter.STAGE2_Q
            a0_2 = DspConstants.UNITY + k2_q + k2_sq
            b0_2 = DspConstants.UNITY
            b1_2 = -2.0
            b2_2 = DspConstants.UNITY
            a1_2 = 2.0 * (k2_sq - DspConstants.UNITY) / a0_2
            a2_2 = (DspConstants.UNITY - k2_q + k2_sq) / a0_2
            return np.array(
                [
                    [b0_1, b1_1, b2_1, DspConstants.UNITY, a1_1, a2_1],
                    [b0_2, b1_2, b2_2, DspConstants.UNITY, a1_2, a2_2],
                ],
                dtype=np.float64,
            )
        except Exception as exc:
            raise RuntimeError("KWeightingLoudnessMeter.c_BuildKWeightingSos failed") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Compute bilinear K-weighting SOS for sample_rate and size 400 ms window."""
        try:
            if (
                isinstance(sample_rate, bool)
                or not isinstance(sample_rate, int)
                or sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return False
            sos = self.c_BuildKWeightingSos(sample_rate)
            if not self.__m_cascade.m_set_sos(sos):
                return False
            window = DspUnitConverter.s_MsToSamples(self.MOMENTARY_WINDOW_MS, sample_rate)
            self.__m_win_samples = max(1, window)
            self.__m_ring_sq_i64 = np.zeros(self.__m_win_samples, dtype=np.int64)
            if not self.__m_ensure_scratch(DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY):
                return False
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def __m_block_energy(self, samples: np.ndarray, count: int) -> np.ndarray:
        """K-weight samples[:count] and return their squares as fixed-point integers."""
        try:
            kw_view = self.__m_kw_buf[:count]
            self.__m_cascade.m_process_into(samples[:count], kw_view)
            sq_view = self.__m_sq_f64[:count]
            blk_i64 = self.__m_block_i64[:count]
            np.copyto(sq_view, kw_view, casting="unsafe")
            np.square(sq_view, out=sq_view)
            np.minimum(sq_view, self.MAX_SQUARED_SAMPLE, out=sq_view)
            if not math.isfinite(float(sq_view.sum())):
                # A NaN would wrap the fixed-point sum; count such samples as silence.
                SampleSanitizer.s_SanitizeInto(sq_view, sq_view)
            np.multiply(sq_view, float(self.ENERGY_SCALE), out=sq_view)
            np.rint(sq_view, out=sq_view)
            np.copyto(blk_i64, sq_view, casting="unsafe")
            return blk_i64
        except Exception as exc:
            raise RuntimeError("KWeightingLoudnessMeter.__m_block_energy failed") from exc
        finally:
            pass

    def __m_push_energy(self, blk_i64: np.ndarray, count: int) -> bool:
        """Put the block into the 400 ms ring and keep the running sum."""
        try:
            win = self.__m_win_samples
            if count >= win:
                np.copyto(self.__m_ring_sq_i64, blk_i64[count - win : count])
                self.__m_running_sum_i64 = int(np.sum(self.__m_ring_sq_i64, dtype=np.int64))
                self.__m_ring_pos = 0
                return True
            pos = self.__m_ring_pos
            first = min(count, win - pos)
            second = count - first
            old_sum = int(np.sum(self.__m_ring_sq_i64[pos : pos + first], dtype=np.int64))
            if second > 0:
                old_sum += int(np.sum(self.__m_ring_sq_i64[:second], dtype=np.int64))
            np.copyto(self.__m_ring_sq_i64[pos : pos + first], blk_i64[:first])
            if second > 0:
                np.copyto(self.__m_ring_sq_i64[:second], blk_i64[first:count])
            new_sum = int(np.sum(blk_i64, dtype=np.int64))
            self.__m_running_sum_i64 = max(0, self.__m_running_sum_i64 - old_sum + new_sum)
            self.__m_ring_pos = (pos + count) % win
            return True
        except Exception as exc:
            raise RuntimeError("KWeightingLoudnessMeter.__m_push_energy failed") from exc
        finally:
            pass

    def __m_read_lufs(self) -> float:
        """Turn the running sum into Momentary LUFS and keep it."""
        try:
            denom = float(self.__m_win_samples) * float(self.ENERGY_SCALE)
            mean_sq = float(self.__m_running_sum_i64) / denom
            raw_lufs = (
                DspUnitConverter.s_PowerRatioToDb(mean_sq, min_ratio=DspPrimitiveConstants.EPSILON)
                + self.LUFS_OFFSET_DB
            )
            self.__m_momentary_lufs = max(self.MIN_LUFS_DB, min(self.MAX_LUFS_DB, raw_lufs))
            return self.__m_momentary_lufs
        except Exception as exc:
            raise RuntimeError("KWeightingLoudnessMeter.__m_read_lufs failed") from exc
        finally:
            pass

    def m_process_block(self, samples: np.ndarray, count: int) -> float:
        """Filter samples[:count], update 400 ms energy ring, and return Momentary LUFS."""
        try:
            if samples is None or count <= 0:
                return self.__m_momentary_lufs
            if not self.__m_ensure_scratch(count):
                raise RuntimeError("scratch buffers cannot be grown")
            if not self.__m_push_energy(self.__m_block_energy(samples, count), count):
                raise RuntimeError("energy ring cannot be updated")
            return self.__m_read_lufs()
        except Exception as exc:
            raise RuntimeError("KWeightingLoudnessMeter.m_process_block failed") from exc
        finally:
            pass

    def m_get_momentary_lufs(self) -> float:
        """Return latest Momentary LUFS readout."""
        try:
            return self.__m_momentary_lufs
        except Exception:
            return self.MIN_LUFS_DB
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset K-weighting DF2T states, energy ring, and momentary readout."""
        try:
            self.__m_cascade.m_reset()
            self.__m_ring_sq_i64.fill(0)
            self.__m_ring_pos = 0
            self.__m_running_sum_i64 = 0
            self.__m_momentary_lufs = self.MIN_LUFS_DB
            return True
        except Exception:
            return False
        finally:
            pass
