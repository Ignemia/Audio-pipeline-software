"""Smith & Gossett (1984) polyphase Kaiser-windowed sinc variable-rate ASRC."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.scratch_buffer import ScratchBuffer


class VariableRateResampler:
    """256-phase 16-tap polyphase sinc ASRC supporting sub-ppm clock-drift modulation."""

    def __init__(
        self,
        src_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        dst_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        phases: int = ClockDriftConstants.PHASES,
        taps: int = ClockDriftConstants.TAPS,
    ) -> None:
        """Initialize polyphase sinc ASRC state and history buffer."""
        try:
            self.__m_src_rate: int = src_rate
            self.__m_dst_rate: int = dst_rate
            self.__m_phases: int = max(16, phases)
            t_even = max(4, taps)
            if (t_even % 2) != 0:
                t_even += 1
            self.__m_taps: int = t_even
            self.__m_half: int = t_even // 2
            self.__m_nominal_step: float = DspConstants.UNITY
            self.__m_poly_table: np.ndarray = np.ones(
                (self.__m_phases + 1, self.__m_taps), dtype=np.float32
            )
            self.__m_offsets: np.ndarray = np.arange(
                -(self.__m_half - 1), self.__m_half + 1, dtype=np.int32
            )
            cap = max(ClockDriftConstants.WORK_INITIAL_CAPACITY, self.__m_taps * 4)
            self.__m_work_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_work_len: int = self.__m_taps
            self.__m_phase: float = float(self.__m_half - 1)
            self.m_configure(src_rate=src_rate, dst_rate=dst_rate)
        except Exception as exc:
            raise RuntimeError("Failed to initialize VariableRateResampler") from exc
        finally:
            pass

    def m_configure(self, src_rate: int, dst_rate: int) -> ServiceResult[bool]:
        """Precompute normalized Kaiser-sinc polyphase table for src_rate -> dst_rate."""
        try:
            if (
                src_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or src_rate > DspBaseConstants.MAX_SAMPLE_RATE
                or dst_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or dst_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return ServiceResult.s_Err(
                    f"{ClockDriftConstants.MSG_INVALID_RATE}: {src_rate} -> {dst_rate}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self.__m_src_rate = src_rate
            self.__m_dst_rate = dst_rate
            self.__m_nominal_step = float(self.__m_src_rate) / float(self.__m_dst_rate)
            cutoff = ClockDriftConstants.CUTOFF_RATIO * min(
                DspConstants.UNITY,
                float(self.__m_dst_rate) / float(self.__m_src_rate),
            )
            ks = np.arange(self.__m_taps, dtype=np.float64) - float(self.__m_half - 1)
            ps = np.arange(self.__m_phases + 1, dtype=np.float64) / float(self.__m_phases)
            u = ks[None, :] - ps[:, None]
            arg = np.clip(
                DspConstants.UNITY - np.square(u / float(self.__m_half)),
                DspConstants.ZERO,
                DspConstants.UNITY,
            )
            i0_beta = float(np.i0(ClockDriftConstants.KAISER_BETA))
            win = np.where(
                np.abs(u) <= float(self.__m_half),
                np.i0(ClockDriftConstants.KAISER_BETA * np.sqrt(arg))
                / max(DspPrimitiveConstants.EPSILON, i0_beta),
                DspConstants.ZERO,
            )
            table = cutoff * np.sinc(cutoff * u) * win
            row_sums = np.sum(table, axis=1, keepdims=True)
            row_sums = np.where(
                np.abs(row_sums) > DspPrimitiveConstants.EPSILON,
                row_sums,
                DspConstants.UNITY,
            )
            table /= row_sums
            self.__m_poly_table = table.astype(np.float32)
            self.m_reset()
            return ServiceResult.s_Ok(True, ClockDriftConstants.MSG_CONFIGURED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_get_src_rate(self) -> int:
        """Return configured nominal source rate in Hz."""
        try:
            return self.__m_src_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_get_dst_rate(self) -> int:
        """Return configured destination rate in Hz."""
        try:
            return self.__m_dst_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_get_queued_src_samples(self) -> float:
        """Return fractional unread source samples buffered inside history tail."""
        try:
            return float(self.__m_work_len - self.__m_half) - self.__m_phase
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_group_delay_src_samples(self) -> float:
        """Return linear-phase FIR interpolation half-span in source samples."""
        try:
            return float(self.__m_half - 1)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_is_unity_passthrough_ready(self, ratio_corr: float = DspConstants.UNITY) -> bool:
        """Return True when integer-aligned unity rate allows zero-transient passthrough."""
        try:
            return (
                self.__m_src_rate == self.__m_dst_rate
                and abs(float(ratio_corr) - DspConstants.UNITY)
                <= ClockDriftConstants.UNITY_RATIO_DEADBAND
                and abs(self.__m_phase - round(self.__m_phase))
                <= ClockDriftConstants.PHASE_ALIGN_TOLERANCE
            )
        except Exception:
            return False
        finally:
            pass

    def m_needed_source_samples(
        self,
        out_count: int,
        ratio_corr: float = DspConstants.UNITY,
    ) -> int:
        """Return exact integer source samples required to synthesize out_count samples."""
        try:
            if out_count <= 0:
                return 0
            step = self.__m_nominal_step * float(ratio_corr)
            last_pos = self.__m_phase + float(out_count - 1) * step
            max_idx = math.floor(last_pos) + self.__m_half
            return max(0, max_idx + 1 - self.__m_work_len)
        except Exception:
            return 0
        finally:
            pass

    def __m_append_sanitized_history(self, new_src: np.ndarray) -> int:
        """Append sanitized source samples into pre-allocated __m_work_buf."""
        try:
            n_new = int(new_src.shape[0])
            if n_new <= 0:
                return self.__m_work_len
            needed_cap = self.__m_work_len + n_new
            if self.__m_work_buf.shape[0] < needed_cap:
                self.__m_work_buf = ScratchBuffer.s_Ensure(
                    self.__m_work_buf, max(needed_cap, self.__m_work_buf.shape[0] * 2)
                )
            DspUnitConverter.s_SanitizeInto(
                new_src, self.__m_work_buf[self.__m_work_len : needed_cap]
            )
            self.__m_work_len = needed_cap
            return self.__m_work_len
        except Exception as exc:
            raise RuntimeError("VariableRateResampler.__m_append_sanitized_history failed") from exc
        finally:
            pass

    def m_passthrough_into(
        self, new_src: np.ndarray, out_dst: np.ndarray, out_count: int
    ) -> int:
        """Exact sample-for-sample passthrough while keeping history valid."""
        try:
            if new_src is None or out_dst is None:
                return 0
            req = min(out_count, int(new_src.shape[0]), int(out_dst.shape[0]))
            if req <= 0:
                return 0
            DspUnitConverter.s_SanitizeInto(new_src[:req], out_dst[:req])
            self.__m_append_sanitized_history(out_dst[:req])
            if self.__m_work_len > self.__m_taps:
                drop = self.__m_work_len - self.__m_taps
                self.__m_work_buf[: self.__m_taps] = self.__m_work_buf[drop : self.__m_work_len]
                self.__m_work_len = self.__m_taps
            self.__m_phase = float(self.__m_half)
            return req
        except Exception as exc:
            raise RuntimeError("VariableRateResampler.m_passthrough_into failed") from exc
        finally:
            pass

    def m_synthesize_into(
        self,
        new_src: np.ndarray,
        out_dst: np.ndarray,
        out_count: int,
        ratio_corr: float = DspConstants.UNITY,
    ) -> int:
        """Synthesize out_count samples into out_dst[:out_count]."""
        try:
            if new_src is None or out_dst is None:
                return 0
            req = min(out_count, int(out_dst.shape[0]))
            if req <= 0:
                return 0
            total_len = self.__m_append_sanitized_history(new_src)
            step = self.__m_nominal_step * float(ratio_corr)
            pos = self.__m_phase + np.arange(req, dtype=np.float64) * step
            idx = np.floor(pos).astype(np.int32)
            frac = np.clip(pos - idx, DspConstants.ZERO, DspConstants.UNITY)
            pf = frac * float(self.__m_phases)
            p0 = np.clip(np.floor(pf).astype(np.int32), 0, self.__m_phases - 1)
            alpha = (pf - p0).astype(np.float32)
            max_safe_idx = max(self.__m_half - 1, total_len - self.__m_half - 1)
            np.clip(idx, self.__m_half - 1, max_safe_idx, out=idx)
            win_x = self.__m_work_buf[idx[:, None] + self.__m_offsets[None, :]]
            y0 = np.einsum("ij,ij->i", win_x, self.__m_poly_table[p0])
            y1 = np.einsum("ij,ij->i", win_x, self.__m_poly_table[p0 + 1])
            rendered = y0 + alpha * (y1 - y0)
            DspUnitConverter.s_SanitizeInto(rendered, out_dst[:req])
            next_phase = self.__m_phase + float(req) * step
            max_drop = max(0, total_len - self.__m_taps)
            drop = max(0, min(max_drop, math.floor(next_phase) - (self.__m_half - 1)))
            if drop > 0:
                rem = total_len - drop
                self.__m_work_buf[:rem] = self.__m_work_buf[drop:total_len]
                self.__m_work_len = rem
                self.__m_phase = next_phase - float(drop)
            else:
                self.__m_phase = next_phase
            return req
        except Exception as exc:
            raise RuntimeError("VariableRateResampler.m_synthesize_into failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear filter history tail and reset fractional accumulator."""
        try:
            self.__m_work_buf.fill(DspConstants.ZERO)
            self.__m_work_len = self.__m_taps
            self.__m_phase = float(self.__m_half - 1)
            return True
        except Exception:
            return False
        finally:
            pass
