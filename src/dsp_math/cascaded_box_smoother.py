"""Drift-free K=3 cascaded box FIR smoother using fixed-point int64 prefix sums.

References:
- [DP-4] G. Luff / Signalsmith Audio (2021, 2022), Box-Filters Without Accumulating Errors
  and Cascaded Box-Filter Smoothing Filters
- ``docs/dsp_research/dynamics_primitives.md``
"""

import math

import numpy as np

from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.unit_converter import DspUnitConverter


class CascadedBoxSmoother:
    """Cascaded K-stage uniform box FIR smoother (C2 quadratic B-spline S-curve at K=3)."""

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
        self._capacity: int = max(1, int(capacity))
        self._span_samples: int = 0
        self._stages: int = self.DEFAULT_STAGES
        self._box_lens: tuple[int, ...] = (1, 1, 1)
        self._histories_i64: list[np.ndarray] = []
        self._work_i64: np.ndarray = np.empty(0, dtype=np.int64)
        self._combined_i64: np.ndarray = np.empty(0, dtype=np.int64)
        self._prefix_i64: np.ndarray = np.empty(0, dtype=np.int64)
        self._f64_work: np.ndarray = np.empty(0, dtype=np.float64)
        self.configure(span_samples=span_samples, stages=stages, initial_value=initial_value)

    def _ensure_scratch(self, count: int) -> bool:
        max_hist = max((length - 1 for length in self._box_lens), default=0)
        cap = max(count, self._capacity)
        self._work_i64 = ScratchBuffer.ensure(self._work_i64, cap, fill=0)
        self._f64_work = ScratchBuffer.ensure(self._f64_work, cap, fill=0.0)
        self._combined_i64 = ScratchBuffer.ensure(
            self._combined_i64, max_hist + cap, fill=0
        )
        self._prefix_i64 = ScratchBuffer.ensure(
            self._prefix_i64, max_hist + cap, fill=0
        )
        return True

    def configure(
        self,
        span_samples: int,
        stages: int = DEFAULT_STAGES,
        initial_value: float = DspConstants.ZERO,
    ) -> bool:
        """Partition span S across K box stages (L_i = s_i + 1) and reset history."""
        span = max(0, int(span_samples))
        k = max(self.MIN_STAGES, min(self.MAX_STAGES, int(stages)))
        self._span_samples = span
        self._stages = k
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
        self._box_lens = tuple(lens)
        self._histories_i64 = histories
        self._ensure_scratch(self._capacity)
        return self.reset(initial_value=initial_value)

    def process_block_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Smooth src[:count] into dst[:count] via drift-free int64 cascaded box prefix sums."""
        if count <= 0:
            return 0
        if self._span_samples <= 0:
            np.copyto(dst[:count], src[:count], casting="unsafe")
            return count
        self._ensure_scratch(count)
        f64_view = self._f64_work[:count]
        work = self._work_i64[:count]
        scale = float(self.FIXED_SCALE)
        DspUnitConverter.sanitize_into(src[:count], f64_view)
        np.clip(f64_view, self.MIN_INPUT_VAL, self.MAX_INPUT_VAL, out=f64_view)
        np.multiply(f64_view, scale, out=f64_view)
        np.rint(f64_view, out=f64_view)
        np.copyto(work, f64_view, casting="unsafe")
        for stage_idx in range(self._stages):
            box_len = self._box_lens[stage_idx]
            if box_len <= 1:
                continue
            hist = self._histories_i64[stage_idx]
            hist_len = box_len - 1
            total = hist_len + count
            comb = self._combined_i64[:total]
            pref = self._prefix_i64[:total]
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

    def get_span_samples(self) -> int:
        """Return smoothing span S = L_sm - 1 in samples."""
        return self._span_samples

    def get_kernel_length(self) -> int:
        """Return total cascaded FIR kernel length L_sm = S + 1 in samples."""
        return self._span_samples + 1

    def reset(self, initial_value: float = DspConstants.ZERO) -> bool:
        """Fill every stage delay history with clamped finite quantized initial_value."""
        init_val = float(initial_value)
        if not math.isfinite(init_val):
            init_val = DspConstants.ZERO
        init_val = max(self.MIN_INPUT_VAL, min(self.MAX_INPUT_VAL, init_val))
        q_init = int(round(init_val * float(self.FIXED_SCALE)))
        for hist in self._histories_i64:
            if hist.shape[0] > 0:
                hist.fill(q_init)
        return True
