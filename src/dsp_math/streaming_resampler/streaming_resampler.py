"""Stateful polyphase FIR streaming resampler."""

import math

import numpy as np
from scipy.signal import firwin

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.resampler_constants import ResamplerConstants
from src.dsp_math.sample_sanitizer import SampleSanitizer


class StreamingResampler:
    """Stateful rational polyphase FIR resampler preserving phase continuity."""

    def __init__(
        self,
        src_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        dst_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
    ) -> None:
        """Initialize polyphase resampler for src_rate -> dst_rate."""
        try:
            self.__m_up_factor: int = 1
            self.__m_down_factor: int = 1
            self.__m_is_identity: bool = True
            self.__m_taps_per_phase: int = 1
            self.__m_poly_taps: np.ndarray = np.ones((1, 1), dtype=np.float32)
            self.__m_history: np.ndarray = np.zeros(0, dtype=np.float32)
            self.__m_phase: int = 0
            self.__m_skip: int = 0
            configured = self.m_configure(src_rate=src_rate, dst_rate=dst_rate)
            if configured.m_is_err():
                raise ValueError(configured.m_get_message())
        except Exception as exc:
            raise RuntimeError("Failed to initialize StreamingResampler") from exc
        finally:
            pass

    def m_configure(self, src_rate: int, dst_rate: int) -> ServiceResult[bool]:
        """Build polyphase Kaiser-windowed FIR filter bank for src_rate -> dst_rate."""
        try:
            if (
                src_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or src_rate > DspBaseConstants.MAX_SAMPLE_RATE
                or dst_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or dst_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return ServiceResult.s_Err(
                    f"{ResamplerConstants.MSG_INVALID_RATE}: {src_rate} -> {dst_rate}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self.__m_phase = 0
            self.__m_skip = 0
            if src_rate == dst_rate:
                ready = self.__m_set_identity()
            else:
                ready = self.__m_design_filter(src_rate, dst_rate)
            if not ready:
                return ServiceResult.s_Err(
                    ResamplerConstants.MSG_INVALID_RATE, code=StatusCode.ERROR, data=False
                )
            return ServiceResult.s_Ok(True, ResamplerConstants.MSG_CONFIGURED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def __m_set_identity(self) -> bool:
        """Set up the pass-through used when both rates match."""
        try:
            self.__m_up_factor = 1
            self.__m_down_factor = 1
            self.__m_is_identity = True
            self.__m_taps_per_phase = 1
            self.__m_poly_taps = np.ones((1, 1), dtype=np.float32)
            self.__m_history = np.zeros(0, dtype=np.float32)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_design_filter(self, src_rate: int, dst_rate: int) -> bool:
        """Build the filter phases and an empty history for two different rates."""
        try:
            divisor = math.gcd(src_rate, dst_rate)
            up_factor = dst_rate // divisor
            down_factor = src_rate // divisor
            self.__m_up_factor = up_factor
            self.__m_down_factor = down_factor
            self.__m_is_identity = False
            max_factor = max(up_factor, down_factor)
            taps_per_phase = max(
                ResamplerConstants.MIN_TAPS_PER_PHASE,
                math.ceil((2 * ResamplerConstants.FIR_HALF_LEN) / up_factor),
            )
            total_taps = up_factor * taps_per_phase
            cutoff = ResamplerConstants.NYQUIST_GUARD / float(max_factor)
            proto = firwin(
                numtaps=total_taps,
                cutoff=cutoff,
                window=("kaiser", ResamplerConstants.KAISER_BETA),
            ).astype(np.float32)
            proto *= float(up_factor)
            poly = np.zeros((up_factor, taps_per_phase), dtype=np.float32)
            for phase_index in range(up_factor):
                branch = proto[phase_index::up_factor]
                branch_sum = float(np.sum(branch))
                if abs(branch_sum) > ResamplerConstants.MIN_BRANCH_SUM:
                    branch = branch / branch_sum
                poly[phase_index, :] = branch[::-1]
            self.__m_taps_per_phase = taps_per_phase
            self.__m_poly_taps = poly
            self.__m_history = np.zeros(taps_per_phase - 1, dtype=np.float32)
            return True
        except Exception as exc:
            raise RuntimeError(f"StreamingResampler filter design failed: {exc}") from exc
        finally:
            pass

    def m_get_ratio(self) -> tuple[int, int]:
        """Return reduced rational (up_factor L, down_factor M) tuple."""
        try:
            return (self.__m_up_factor, self.__m_down_factor)
        except Exception:
            return (1, 1)
        finally:
            pass

    def m_is_identity(self) -> bool:
        """Return True when source and destination rates match (no resampling needed)."""
        try:
            return self.__m_is_identity
        except Exception:
            return True
        finally:
            pass

    def m_get_group_delay_samples(self) -> float:
        """Return the exact delay in input samples, averaged over the filter's phases."""
        try:
            if self.__m_is_identity:
                return DspConstants.ZERO
            between_phases = DspConstants.UNITY - DspConstants.UNITY / self.__m_up_factor
            return 0.5 * (float(self.__m_taps_per_phase - 1) + between_phases)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear filter overlap history and polyphase phase accumulator."""
        try:
            self.__m_history.fill(DspConstants.ZERO)
            self.__m_phase = 0
            self.__m_skip = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process(self, chunk: np.ndarray) -> np.ndarray:
        """Resample incoming 1D float32 audio chunk keeping the state across chunks."""
        try:
            if chunk is None:
                return np.zeros(0, dtype=np.float32)
            sanitized = SampleSanitizer.s_SanitizeNonFinite(chunk)
            chunk_len = int(sanitized.shape[0])
            if chunk_len == 0 or self.__m_is_identity:
                return sanitized
            hist_len = self.__m_taps_per_phase - 1
            padded = np.concatenate((self.__m_history, sanitized))
            pending = chunk_len * self.__m_up_factor - self.__m_phase
            max_out = math.ceil(pending / self.__m_down_factor) + ResamplerConstants.OUTPUT_MARGIN
            out = np.empty(max(0, max_out), dtype=np.float32)
            out_count = 0
            pos = self.__m_skip
            phase = self.__m_phase
            up_factor = self.__m_up_factor
            down_factor = self.__m_down_factor
            taps = self.__m_taps_per_phase
            poly = self.__m_poly_taps
            while pos < chunk_len:
                out[out_count] = float(np.dot(padded[pos : pos + taps], poly[phase]))
                out_count += 1
                phase += down_factor
                step, phase = divmod(phase, up_factor)
                pos += step
            self.__m_phase = phase
            self.__m_skip = pos - chunk_len
            self.__m_history[:] = padded[chunk_len : chunk_len + hist_len]
            return SampleSanitizer.s_SanitizeNonFinite(out[:out_count])
        except Exception as exc:
            raise RuntimeError("StreamingResampler.m_process failed") from exc
        finally:
            pass
