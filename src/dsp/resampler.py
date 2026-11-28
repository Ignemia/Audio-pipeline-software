"""Audio sample format adapter and stateful polyphase FIR streaming resampler."""

from enum import Enum
import math
import numpy as np
from scipy.signal import firwin

from src.dsp.base import DspBaseConstants, ServiceResult, StatusCode


class InputSampleType(Enum):
    """Supported hardware PCM input sample formats."""

    FLOAT32 = "float32"
    INT16 = "int16"
    INT24 = "int24"


class ResamplerConstants:
    """Normalization divisors, clipping bounds, and polyphase FIR filter parameters."""

    INT16_SCALE: float = 32768.0
    INT24_SCALE: float = 8388608.0
    INT24_BYTES_PER_SAMPLE: int = 3
    INT24_SIGN_BIT: int = 0x800000
    INT24_SIGN_EXTEND: int = 0x1000000
    MIN_CLIP: float = -1.0
    MAX_CLIP: float = 1.0
    ZERO_FLOAT: float = 0.0
    FIR_HALF_LEN: int = 16
    KAISER_BETA: float = 5.0
    NYQUIST_GUARD: float = 0.96
    MSG_INVALID_RATE: str = "Sample rate out of valid range"
    MSG_CONFIGURED: str = "Streaming resampler configured"


class AudioFormatAdapter:
    """Converts hardware int16/int24/stereo audio into sanitized mono float32 [-1.0, +1.0]."""

    @classmethod
    def sanitize_non_finite(cls, samples: np.ndarray) -> np.ndarray:
        """Replace any NaN or +/-Inf values with 0.0 and clamp within [-1.0, +1.0]."""
        cleaned = np.nan_to_num(
            samples.astype(np.float32, copy=False),
            nan=ResamplerConstants.ZERO_FLOAT,
            posinf=ResamplerConstants.MAX_CLIP,
            neginf=ResamplerConstants.MIN_CLIP,
        )
        return np.clip(cleaned, ResamplerConstants.MIN_CLIP, ResamplerConstants.MAX_CLIP).astype(
            np.float32, copy=False
        )

    @classmethod
    def downmix_to_mono(cls, samples: np.ndarray) -> np.ndarray:
        """Downmix multi-channel (N, C) audio to 1D mono float32 by channel averaging."""
        if samples.ndim == 1:
            return samples.astype(np.float32, copy=False)
        if samples.shape[1] == 1:
            return samples[:, 0].astype(np.float32, copy=False)
        return np.mean(samples, axis=1, dtype=np.float32)

    @classmethod
    def int24_bytes_to_float32(cls, raw_bytes: bytes) -> np.ndarray:
        """Decode packed little-endian 24-bit signed PCM bytes into mono float32 [-1.0, +1.0]."""
        stride = ResamplerConstants.INT24_BYTES_PER_SAMPLE
        sample_count = len(raw_bytes) // stride
        if sample_count == 0:
            return np.zeros(0, dtype=np.float32)

        byte_arr = np.frombuffer(raw_bytes[: sample_count * stride], dtype=np.uint8).reshape(
            sample_count, stride
        )
        raw_i32 = (
            byte_arr[:, 0].astype(np.int32)
            | (byte_arr[:, 1].astype(np.int32) << 8)
            | (byte_arr[:, 2].astype(np.int32) << 16)
        )
        # Sign-extend negative 24-bit integers
        signed = np.where(
            (raw_i32 & ResamplerConstants.INT24_SIGN_BIT) != 0,
            raw_i32 - ResamplerConstants.INT24_SIGN_EXTEND,
            raw_i32,
        )
        scaled = signed.astype(np.float32) / ResamplerConstants.INT24_SCALE
        return cls.sanitize_non_finite(scaled)

    @classmethod
    def to_float32_mono(
        cls,
        raw_samples: np.ndarray,
        sample_type: InputSampleType = InputSampleType.FLOAT32,
    ) -> np.ndarray:
        """Convert integer or float multi-channel buffer into sanitized mono float32."""
        if sample_type == InputSampleType.INT16:
            converted = raw_samples.astype(np.float32) / ResamplerConstants.INT16_SCALE
        elif sample_type == InputSampleType.INT24:
            converted = raw_samples.astype(np.float32) / ResamplerConstants.INT24_SCALE
        else:
            converted = raw_samples.astype(np.float32, copy=False)

        mono = cls.downmix_to_mono(converted)
        return cls.sanitize_non_finite(mono)


class StreamingResampler:
    """Stateful rational polyphase FIR resampler preserving phase continuity across chunks."""

    def __init__(
        self,
        src_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        dst_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
    ) -> None:
        self._src_rate: int = src_rate
        self._dst_rate: int = dst_rate
        self._up_factor: int = 1
        self._down_factor: int = 1
        self._is_identity: bool = True
        self._taps_per_phase: int = 1
        self._poly_taps: np.ndarray = np.ones((1, 1), dtype=np.float32)
        self._history: np.ndarray = np.zeros(0, dtype=np.float32)
        self._phase: int = 0
        self.configure(src_rate=src_rate, dst_rate=dst_rate)

    def configure(self, src_rate: int, dst_rate: int) -> ServiceResult[bool]:
        """Build polyphase Kaiser-windowed FIR filter bank for src_rate -> dst_rate."""
        if (
            src_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or src_rate > DspBaseConstants.MAX_SAMPLE_RATE
            or dst_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or dst_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.err(
                f"{ResamplerConstants.MSG_INVALID_RATE}: {src_rate} -> {dst_rate}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )

        self._src_rate = src_rate
        self._dst_rate = dst_rate
        self._phase = 0

        if src_rate == dst_rate:
            self._up_factor = 1
            self._down_factor = 1
            self._is_identity = True
            self._taps_per_phase = 1
            self._poly_taps = np.ones((1, 1), dtype=np.float32)
            self._history = np.zeros(0, dtype=np.float32)
            return ServiceResult.ok(True, ResamplerConstants.MSG_CONFIGURED)

        divisor = math.gcd(src_rate, dst_rate)
        up = dst_rate // divisor
        down = src_rate // divisor
        self._up_factor = up
        self._down_factor = down
        self._is_identity = False

        # Polyphase bank: L branches each with K taps
        max_factor = max(up, down)
        taps_per_phase = max(4, int(math.ceil((2 * ResamplerConstants.FIR_HALF_LEN) / up)))
        # Ensure at least 2 * FIR_HALF_LEN total filter coverage at input rate
        if taps_per_phase < 16:
            taps_per_phase = 16
        total_taps = up * taps_per_phase

        cutoff = ResamplerConstants.NYQUIST_GUARD / float(max_factor)
        proto = firwin(
            numtaps=total_taps,
            cutoff=cutoff,
            window=("kaiser", ResamplerConstants.KAISER_BETA),
        ).astype(np.float32)
        # Scale unity DC gain for upsampling factor L
        proto *= float(up)

        # Reshape into polyphase matrix [phase p, tap k] in reversed convolution order
        # Normalize each phase branch to exact unity DC gain to eliminate phase ripple
        poly = np.zeros((up, taps_per_phase), dtype=np.float32)
        for p in range(up):
            branch = proto[p::up]
            branch_sum = float(np.sum(branch))
            if abs(branch_sum) > 1e-9:
                branch = branch / branch_sum
            poly[p, :] = branch[::-1]

        self._taps_per_phase = taps_per_phase
        self._poly_taps = poly
        self._history = np.zeros(taps_per_phase - 1, dtype=np.float32)
        return ServiceResult.ok(True, ResamplerConstants.MSG_CONFIGURED)

    def get_ratio(self) -> tuple[int, int]:
        """Return reduced rational (up_factor L, down_factor M) tuple."""
        return (self._up_factor, self._down_factor)

    def is_identity(self) -> bool:
        """Return True when source and destination rates match (zero-copy bypass)."""
        return self._is_identity

    def get_group_delay_samples(self) -> float:
        """Return filter group delay in input samples."""
        if self._is_identity:
            return ResamplerConstants.ZERO_FLOAT
        return float(self._taps_per_phase - 1) * 0.5

    def reset(self) -> bool:
        """Clear filter overlap history and polyphase phase accumulator."""
        self._history.fill(ResamplerConstants.ZERO_FLOAT)
        self._phase = 0
        return True

    def process(self, chunk: np.ndarray) -> np.ndarray:
        """Resample incoming 1D float32 audio chunk with seamless boundary state."""
        sanitized = AudioFormatAdapter.sanitize_non_finite(chunk)
        n = int(sanitized.shape[0])
        if n == 0 or self._is_identity:
            return sanitized

        hist_len = self._taps_per_phase - 1
        padded = np.concatenate((self._history, sanitized))

        # Compute exact output coordinates vectorially
        max_out = int(math.ceil((n * self._up_factor - self._phase) / self._down_factor)) + 2
        out = np.empty(max(0, max_out), dtype=np.float32)
        out_count = 0
        pos = 0
        phase = self._phase
        up = self._up_factor
        down = self._down_factor
        k = self._taps_per_phase
        poly = self._poly_taps

        while pos < n:
            out[out_count] = float(np.dot(padded[pos : pos + k], poly[phase]))
            out_count += 1
            phase += down
            step, phase = divmod(phase, up)
            pos += step

        self._phase = phase
        # Persist exact last (K - 1) input samples for next chunk seam
        self._history[:] = padded[n : n + hist_len]
        return AudioFormatAdapter.sanitize_non_finite(out[:out_count])


__all__ = [
    "InputSampleType",
    "ResamplerConstants",
    "AudioFormatAdapter",
    "StreamingResampler",
]
