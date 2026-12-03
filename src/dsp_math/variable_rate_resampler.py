"""Smith & Gossett (1984) polyphase Kaiser-windowed sinc variable-rate ASRC."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.constants import DspConstants
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.unit_converter import DspUnitConverter


class VariableRateResampler:
    """256-phase 16-tap polyphase sinc ASRC supporting continuous sub-ppm clock-drift modulation."""

    def __init__(
        self,
        src_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        dst_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        phases: int = ClockDriftConstants.PHASES,
        taps: int = ClockDriftConstants.TAPS,
    ) -> None:
        self._src_rate: int = src_rate
        self._dst_rate: int = dst_rate
        self._phases: int = max(16, phases)
        t_even = max(4, taps)
        if (t_even % 2) != 0:
            t_even += 1
        self._taps: int = t_even
        self._half: int = t_even // 2
        self._nominal_step: float = DspConstants.UNITY
        self._poly_table: np.ndarray = np.ones((self._phases + 1, self._taps), dtype=np.float32)
        self._offsets: np.ndarray = np.arange(-(self._half - 1), self._half + 1, dtype=np.int32)
        cap = max(ClockDriftConstants.WORK_INITIAL_CAPACITY, self._taps * 4)
        self._work_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._work_len: int = self._taps
        self._phase: float = float(self._half - 1)
        self.configure(src_rate=src_rate, dst_rate=dst_rate)

    def configure(self, src_rate: int, dst_rate: int) -> ServiceResult[bool]:
        """Precompute normalized (phases + 1, taps) Kaiser-sinc polyphase table for src_rate ->
        dst_rate.
        """
        if (
            src_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or src_rate > DspBaseConstants.MAX_SAMPLE_RATE
            or dst_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or dst_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.err(
                f"{ClockDriftConstants.MSG_INVALID_RATE}: {src_rate} -> {dst_rate}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )

        self._src_rate = src_rate
        self._dst_rate = dst_rate
        self._nominal_step = float(self._src_rate) / float(self._dst_rate)

        cutoff = ClockDriftConstants.CUTOFF_RATIO * min(
            DspConstants.UNITY,
            float(self._dst_rate) / float(self._src_rate),
        )
        ks = np.arange(self._taps, dtype=np.float64) - float(self._half - 1)
        ps = np.arange(self._phases + 1, dtype=np.float64) / float(self._phases)
        u = ks[None, :] - ps[:, None]

        arg = np.clip(
            DspConstants.UNITY - np.square(u / float(self._half)),
            DspConstants.ZERO,
            DspConstants.UNITY,
        )
        i0_beta = float(np.i0(ClockDriftConstants.KAISER_BETA))
        win = np.where(
            np.abs(u) <= float(self._half),
            np.i0(ClockDriftConstants.KAISER_BETA * np.sqrt(arg))
            / max(ClockDriftConstants.EPSILON_NORM, i0_beta),
            DspConstants.ZERO,
        )
        table = cutoff * np.sinc(cutoff * u) * win
        row_sums = np.sum(table, axis=1, keepdims=True)
        row_sums = np.where(
            np.abs(row_sums) > ClockDriftConstants.EPSILON_NORM, row_sums, DspConstants.UNITY
        )
        table /= row_sums
        self._poly_table = table.astype(np.float32)

        self.reset()
        return ServiceResult.ok(True, ClockDriftConstants.MSG_CONFIGURED)

    def get_src_rate(self) -> int:
        """Return configured nominal source rate in Hz."""
        return self._src_rate

    def get_dst_rate(self) -> int:
        """Return configured destination rate in Hz."""
        return self._dst_rate

    def get_queued_src_samples(self) -> float:
        """Return fractional unread source samples currently buffered inside history tail."""
        return float(self._work_len - self._half) - self._phase

    def get_group_delay_src_samples(self) -> float:
        """Return linear-phase FIR interpolation half-span in source samples."""
        return float(self._half - 1)

    def is_unity_passthrough_ready(self, ratio_corr: float = DspConstants.UNITY) -> bool:
        """Return True when integer-aligned unity rate allows exact zero-transient passthrough."""
        return (
            self._src_rate == self._dst_rate
            and abs(float(ratio_corr) - DspConstants.UNITY)
            <= ClockDriftConstants.UNITY_RATIO_DEADBAND
            and abs(self._phase - round(self._phase)) <= ClockDriftConstants.PHASE_ALIGN_TOLERANCE
        )

    def needed_source_samples(
        self,
        out_count: int,
        ratio_corr: float = DspConstants.UNITY,
    ) -> int:
        """Return exact integer source samples required to synthesize out_count samples at
        ratio_corr.
        """
        if out_count <= 0:
            return 0
        step = self._nominal_step * float(ratio_corr)
        last_pos = self._phase + float(out_count - 1) * step
        max_idx = math.floor(last_pos) + self._half
        return max(0, max_idx + 1 - self._work_len)

    def _append_sanitized_history(self, new_src: np.ndarray) -> int:
        """Append sanitized source samples into pre-allocated _work_buf."""
        n_new = int(new_src.shape[0])
        if n_new <= 0:
            return self._work_len
        needed_cap = self._work_len + n_new
        if self._work_buf.shape[0] < needed_cap:
            self._work_buf = ScratchBuffer.ensure(
                self._work_buf, max(needed_cap, self._work_buf.shape[0] * 2)
            )
        DspUnitConverter.sanitize_into(new_src, self._work_buf[self._work_len : needed_cap])
        self._work_len = needed_cap
        return self._work_len

    def passthrough_into(self, new_src: np.ndarray, out_dst: np.ndarray, out_count: int) -> int:
        """Exact sample-for-sample passthrough for unperiodic unity streams while keeping history
        valid.
        """
        req = min(out_count, int(new_src.shape[0]), int(out_dst.shape[0]))
        if req <= 0:
            return 0
        DspUnitConverter.sanitize_into(new_src[:req], out_dst[:req])
        self._append_sanitized_history(out_dst[:req])
        if self._work_len > self._taps:
            drop = self._work_len - self._taps
            self._work_buf[: self._taps] = self._work_buf[drop : self._work_len]
            self._work_len = self._taps
        self._phase = float(self._half)
        return req

    def synthesize_into(
        self,
        new_src: np.ndarray,
        out_dst: np.ndarray,
        out_count: int,
        ratio_corr: float = DspConstants.UNITY,
    ) -> int:
        """Synthesize out_count samples into out_dst[:out_count] at nominal_step * ratio_corr."""
        req = min(out_count, int(out_dst.shape[0]))
        if req <= 0:
            return 0

        total_len = self._append_sanitized_history(new_src)
        step = self._nominal_step * float(ratio_corr)
        pos = self._phase + np.arange(req, dtype=np.float64) * step
        idx = np.floor(pos).astype(np.int32)
        frac = np.clip(pos - idx, DspConstants.ZERO, DspConstants.UNITY)

        pf = frac * float(self._phases)
        p0 = np.clip(np.floor(pf).astype(np.int32), 0, self._phases - 1)
        alpha = (pf - p0).astype(np.float32)

        max_safe_idx = max(self._half - 1, total_len - self._half - 1)
        np.clip(idx, self._half - 1, max_safe_idx, out=idx)

        win_x = self._work_buf[idx[:, None] + self._offsets[None, :]]
        y0 = np.einsum("ij,ij->i", win_x, self._poly_table[p0])
        y1 = np.einsum("ij,ij->i", win_x, self._poly_table[p0 + 1])
        rendered = y0 + alpha * (y1 - y0)
        DspUnitConverter.sanitize_into(rendered, out_dst[:req])

        next_phase = self._phase + float(req) * step
        max_drop = max(0, total_len - self._taps)
        drop = max(0, min(max_drop, math.floor(next_phase) - (self._half - 1)))
        if drop > 0:
            rem = total_len - drop
            self._work_buf[:rem] = self._work_buf[drop:total_len]
            self._work_len = rem
            self._phase = next_phase - float(drop)
        else:
            self._phase = next_phase
        return req

    def reset(self) -> bool:
        """Clear filter history tail and reset fractional accumulator cleanly."""
        self._work_buf.fill(DspConstants.ZERO)
        self._work_len = self._taps
        self._phase = float(self._half - 1)
        return True
