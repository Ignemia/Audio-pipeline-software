"""Stateful polyphase FIR streaming resampler."""

import math

import numpy as np
from scipy.signal import firwin

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math.constants import DspConstants
from src.dsp_math.resampler_constants import ResamplerConstants
from src.dsp_math.audio_format_adapter import AudioFormatAdapter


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
            return DspConstants.ZERO
        return float(self._taps_per_phase - 1) * 0.5

    def reset(self) -> bool:
        """Clear filter overlap history and polyphase phase accumulator."""
        self._history.fill(DspConstants.ZERO)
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
