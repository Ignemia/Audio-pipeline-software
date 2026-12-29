"""Stateful polyphase FIR streaming resampler."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants, SampleRateRange, ServiceResult, StatusCode
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.polyphase_kernel_designer import PolyphaseKernelDesigner
from src.dsp_math.resampler_constants import ResamplerConstants
from src.dsp_math.sample_sanitizer import SampleSanitizer
from src.dsp_math.scratch_buffer import ScratchBuffer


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
            # The filter history, followed by the block that is being resampled.
            self.__m_input: np.ndarray = np.zeros(0, dtype=np.float32)
            self.__m_output: np.ndarray = np.zeros(0, dtype=np.float32)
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
        """Prepare the filter phases for src_rate -> dst_rate and clear the history."""
        try:
            whole = SampleRateRange.s_ContainsWhole
            if not (whole(src_rate) and whole(dst_rate)):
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
            self.__m_reserve(DspBaseConstants.MAX_BLOCK_SAMPLES)
            self.__m_input.fill(DspConstants.ZERO)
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
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_design_filter(self, src_rate: int, dst_rate: int) -> bool:
        """Set up the filter phases and an empty history for two different rates."""
        try:
            divisor = math.gcd(src_rate, dst_rate)
            up_factor = dst_rate // divisor
            down_factor = src_rate // divisor
            self.__m_up_factor = up_factor
            self.__m_down_factor = down_factor
            self.__m_is_identity = False
            poly = PolyphaseKernelDesigner.s_RationalPhases(up_factor, down_factor)
            taps_per_phase = int(poly.shape[1])
            self.__m_taps_per_phase = taps_per_phase
            self.__m_poly_taps = poly
            return True
        except Exception as exc:
            raise RuntimeError(f"StreamingResampler filter design failed: {exc}") from exc
        finally:
            pass

    def __m_output_limit(self, block_length: int) -> int:
        """Return the most samples a block of this length can give."""
        try:
            pending = block_length * self.__m_up_factor
            return math.ceil(pending / self.__m_down_factor) + ResamplerConstants.OUTPUT_MARGIN
        except Exception as exc:
            raise RuntimeError("StreamingResampler.__m_output_limit failed") from exc
        finally:
            pass

    def __m_reserve(self, block_length: int) -> int:
        """Make room for the largest block Settings offers, so the audio thread never grows it."""
        try:
            needed_input = self.__m_taps_per_phase - 1 + block_length
            if self.__m_input.shape[0] < needed_input:
                self.__m_input = np.zeros(needed_input, dtype=np.float32)
            needed_output = self.__m_output_limit(block_length)
            if self.__m_output.shape[0] < needed_output:
                self.__m_output = np.zeros(needed_output, dtype=np.float32)
            return needed_output
        except Exception as exc:
            raise RuntimeError("StreamingResampler.__m_reserve failed") from exc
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
            self.__m_input.fill(DspConstants.ZERO)
            self.__m_phase = 0
            self.__m_skip = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process(self, chunk: np.ndarray) -> np.ndarray:
        """Resample a 1D float32 chunk keeping the state across chunks; returns a new array."""
        try:
            return self.m_process_shared(chunk).copy()
        except Exception as exc:
            raise RuntimeError("StreamingResampler.m_process failed") from exc
        finally:
            pass

    def m_process_shared(self, chunk: np.ndarray) -> np.ndarray:
        """Like m_process, without allocating: the result is valid until the next call."""
        try:
            chunk_len = 0 if chunk is None else int(chunk.shape[0])
            if chunk_len == 0:
                return self.__m_output[:0]
            hist_len = self.__m_taps_per_phase - 1
            self.__m_input = ScratchBuffer.s_GrowKeeping(
                self.__m_input, hist_len + chunk_len, hist_len
            )
            self.__m_output = ScratchBuffer.s_Ensure(
                self.__m_output, self.__m_output_limit(chunk_len)
            )
            block = self.__m_input[hist_len : hist_len + chunk_len]
            self.c_CleanInto(chunk, block)
            if self.__m_is_identity:
                np.copyto(self.__m_output[:chunk_len], block)
                return self.__m_output[:chunk_len]
            out = self.__m_output[: self.__m_filter(chunk_len)]
            self.c_CleanInto(out, out)
            self.__m_input[:hist_len] = self.__m_input[chunk_len : chunk_len + hist_len]
            return out
        except Exception as exc:
            raise RuntimeError("StreamingResampler.m_process_shared failed") from exc
        finally:
            pass

    @staticmethod
    def c_CleanInto(source: np.ndarray, out: np.ndarray) -> bool:
        """Copy source into out without NaN and Inf and within full scale."""
        try:
            SampleSanitizer.s_SanitizeInto(source, out)
            np.clip(out, ResamplerConstants.MIN_CLIP, ResamplerConstants.MAX_CLIP, out=out)
            return True
        except Exception as exc:
            raise RuntimeError("StreamingResampler samples cannot be cleaned") from exc
        finally:
            pass

    def __m_filter(self, chunk_len: int) -> int:
        """Filter history and block into the output array; return the sample count."""
        try:
            source = self.__m_input
            out = self.__m_output
            out_count = 0
            pos = self.__m_skip
            phase = self.__m_phase
            up_factor = self.__m_up_factor
            down_factor = self.__m_down_factor
            taps = self.__m_taps_per_phase
            poly = self.__m_poly_taps
            while pos < chunk_len:
                out[out_count] = float(np.dot(source[pos : pos + taps], poly[phase]))
                out_count += 1
                phase += down_factor
                step, phase = divmod(phase, up_factor)
                pos += step
            self.__m_phase = phase
            self.__m_skip = pos - chunk_len
            return out_count
        except Exception as exc:
            raise RuntimeError("StreamingResampler.__m_filter failed") from exc
        finally:
            pass
