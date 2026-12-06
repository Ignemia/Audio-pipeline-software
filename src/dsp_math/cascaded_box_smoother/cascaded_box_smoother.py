"""Drift-free K=3 cascaded box FIR smoother using fixed-point int64 prefix sums."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.scratch_buffer import ScratchBuffer


class CascadedBoxSmoother:
    """Cascaded K-stage uniform box FIR smoother (C2 quadratic B-spline at K=3)."""

    FIXED_SCALE: int = 1 << 32
    DEFAULT_STAGES: int = 3
    MIN_STAGES: int = 1
    MAX_STAGES: int = 6
    MIN_INPUT_VAL: float = -144.0
    MAX_INPUT_VAL: float = 48.0

    def __init__(
        self,
        span_samples: int = 0,
        stages: int = DEFAULT_STAGES,
        initial_value: float = DspConstants.ZERO,
        capacity: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
    ) -> None:
        """Initialize cascaded box filter stages and scratch buffers."""
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_span_samples: int = 0
            self.__m_stages: int = self.DEFAULT_STAGES
            self.__m_box_lens: tuple[int, ...] = (1, 1, 1)
            self.__m_histories_i64: list[np.ndarray] = []
            self.__m_work_i64: np.ndarray = np.empty(0, dtype=np.int64)
            self.__m_combined_i64: np.ndarray = np.empty(0, dtype=np.int64)
            self.__m_prefix_i64: np.ndarray = np.empty(0, dtype=np.int64)
            self.__m_f64_work: np.ndarray = np.empty(0, dtype=np.float64)
            self.m_configure(
                span_samples=span_samples,
                stages=stages,
                initial_value=initial_value,
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize CascadedBoxSmoother") from exc
        finally:
            pass

    def __m_ensure_scratch(self, count: int) -> bool:
        """Grow int64/float64 scratch buffers when block count exceeds capacity."""
        try:
            max_hist = max((length - 1 for length in self.__m_box_lens), default=0)
            cap = max(count, self.__m_capacity)
            self.__m_work_i64 = ScratchBuffer.s_Ensure(self.__m_work_i64, cap, fill=0)
            self.__m_f64_work = ScratchBuffer.s_Ensure(self.__m_f64_work, cap, fill=0.0)
            self.__m_combined_i64 = ScratchBuffer.s_Ensure(
                self.__m_combined_i64, max_hist + cap, fill=0
            )
            self.__m_prefix_i64 = ScratchBuffer.s_Ensure(
                self.__m_prefix_i64, max_hist + cap, fill=0
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(
        self,
        span_samples: int,
        stages: int = DEFAULT_STAGES,
        initial_value: float = DspConstants.ZERO,
    ) -> bool:
        """Partition span S across K box stages (L_i = s_i + 1) and reset history."""
        try:
            span = max(0, span_samples)
            k = max(self.MIN_STAGES, min(self.MAX_STAGES, stages))
            self.__m_span_samples = span
            self.__m_stages = k
            rem = span
            lens: list[int] = []
            histories: list[np.ndarray] = []
            for idx in range(k):
                remaining_stages = k - idx
                sub_span = rem // remaining_stages
                rem -= sub_span
                box_len = sub_span + 1
                lens.append(box_len)
                histories.append(np.zeros(max(0, box_len - 1), dtype=np.int64))
            self.__m_box_lens = tuple(lens)
            self.__m_histories_i64 = histories
            self.__m_ensure_scratch(self.__m_capacity)
            return self.m_reset(initial_value=initial_value)
        except Exception:
            return False
        finally:
            pass

    def m_process_block_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Smooth src[:count] into dst[:count] via drift-free int64 prefix sums."""
        try:
            if src is None or dst is None or count <= 0:
                return 0
            if self.__m_span_samples <= 0:
                np.copyto(dst[:count], src[:count], casting="unsafe")
                return count
            self.__m_ensure_scratch(count)
            f64_view = self.__m_f64_work[:count]
            work = self.__m_work_i64[:count]
            scale = float(self.FIXED_SCALE)
            DspUnitConverter.s_SanitizeInto(src[:count], f64_view)
            np.clip(f64_view, self.MIN_INPUT_VAL, self.MAX_INPUT_VAL, out=f64_view)
            np.multiply(f64_view, scale, out=f64_view)
            np.rint(f64_view, out=f64_view)
            np.copyto(work, f64_view, casting="unsafe")
            for stage_idx in range(self.__m_stages):
                box_len = self.__m_box_lens[stage_idx]
                if box_len <= 1:
                    continue
                hist = self.__m_histories_i64[stage_idx]
                hist_len = box_len - 1
                total = hist_len + count
                comb = self.__m_combined_i64[:total]
                pref = self.__m_prefix_i64[:total]
                np.copyto(comb[:hist_len], hist)
                np.copyto(comb[hist_len:total], work)
                np.cumsum(comb, dtype=np.int64, out=pref)
                work[0] = int(pref[hist_len]) // box_len
                if count > 1:
                    np.subtract(pref[box_len:total], pref[: count - 1], out=work[1:])
                    np.floor_divide(work[1:], box_len, out=work[1:])
                np.copyto(hist, comb[count:total])
            np.copyto(f64_view, work, casting="unsafe")
            np.divide(f64_view, scale, out=f64_view)
            np.copyto(dst[:count], f64_view, casting="unsafe")
            return count
        except Exception as exc:
            raise RuntimeError("CascadedBoxSmoother.m_process_block_into failed") from exc
        finally:
            pass

    def m_get_span_samples(self) -> int:
        """Return smoothing span S = L_sm - 1 in samples."""
        try:
            return self.__m_span_samples
        except Exception:
            return 0
        finally:
            pass

    def m_get_kernel_length(self) -> int:
        """Return total cascaded FIR kernel length L_sm = S + 1 in samples."""
        try:
            return self.__m_span_samples + 1
        except Exception:
            return 1
        finally:
            pass

    def m_reset(self, initial_value: float = DspConstants.ZERO) -> bool:
        """Fill every stage delay history with clamped finite quantized initial_value."""
        try:
            init_val = float(initial_value)
            if not math.isfinite(init_val):
                init_val = DspConstants.ZERO
            init_val = max(self.MIN_INPUT_VAL, min(self.MAX_INPUT_VAL, init_val))
            q_init = round(init_val * float(self.FIXED_SCALE))
            for hist in self.__m_histories_i64:
                if hist.shape[0] > 0:
                    hist.fill(q_init)
            return True
        except Exception:
            return False
        finally:
            pass
