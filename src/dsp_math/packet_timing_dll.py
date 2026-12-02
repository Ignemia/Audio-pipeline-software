"""Adriaensen (2005) 2nd-order critically-damped Delay-Locked Loop filtering packet arrival timestamps."""

from src.dsp_core import DspBaseConstants
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.constants import DspConstants


class PacketTimingDll:
    """Smooths noisy packet arrival times into a clean local clock model for sawtooth-free fill estimation."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        packet_frames: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        bandwidth_hz: float = ClockDriftConstants.DLL_BANDWIDTH_HZ,
    ) -> None:
        self._sample_rate: int = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._packet_frames: int = max(1, int(packet_frames))
        self._bandwidth_hz: float = max(ClockDriftConstants.DLL_MIN_PERIOD_S, float(bandwidth_hz))
        self._nominal_period_s: float = float(self._packet_frames) / float(self._sample_rate)
        self._b: float = DspConstants.ZERO
        self._c: float = DspConstants.ZERO
        self._t0: float = DspConstants.ZERO
        self._t1: float = DspConstants.ZERO
        self._e2: float = self._nominal_period_s
        self._initialized: bool = False
        self.configure(
            sample_rate=self._sample_rate,
            packet_frames=self._packet_frames,
            bandwidth_hz=self._bandwidth_hz,
        )

    def _recompute_loop_coefficients(self) -> bool:
        """Compute critically-damped (zeta = sqrt(2)/2) 2nd-order DLL loop coefficients."""
        self._nominal_period_s = max(
            ClockDriftConstants.DLL_MIN_PERIOD_S,
            float(self._packet_frames) / float(self._sample_rate),
        )
        omega = DspConstants.TWO_PI * self._bandwidth_hz * self._nominal_period_s
        self._b = ClockDriftConstants.SQRT_TWO * omega
        self._c = omega * omega
        return True

    def configure(
        self,
        sample_rate: int,
        packet_frames: int,
        bandwidth_hz: float = ClockDriftConstants.DLL_BANDWIDTH_HZ,
    ) -> bool:
        """Configure source sample rate, nominal packet size, and DLL bandwidth in Hz."""
        self._sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._packet_frames = max(1, int(packet_frames))
        self._bandwidth_hz = max(ClockDriftConstants.DLL_MIN_PERIOD_S, float(bandwidth_hz))
        self._recompute_loop_coefficients()
        self.reset()
        return True

    def reset_phase(self, timestamp_s: float) -> bool:
        """Re-anchor DLL phase cleanly onto timestamp_s while keeping the period model safe."""
        ts = float(timestamp_s)
        self._e2 = max(ClockDriftConstants.DLL_MIN_PERIOD_S, self._nominal_period_s)
        self._t0 = ts
        self._t1 = ts + self._e2
        self._initialized = True
        return True

    def reset(self) -> bool:
        """Clear DLL initialization and restore nominal period estimate."""
        self._recompute_loop_coefficients()
        self._t0 = DspConstants.ZERO
        self._t1 = self._nominal_period_s
        self._e2 = self._nominal_period_s
        self._initialized = False
        return True

    def update(
        self,
        timestamp_s: float,
        packet_frames: int,
        discontinuity: bool = False,
    ) -> float:
        """Update DLL state on receipt of a packet and return filtered period estimate in seconds."""
        ts = float(timestamp_s)
        p_frames = max(1, int(packet_frames))
        if p_frames != self._packet_frames:
            self._packet_frames = p_frames
            self._recompute_loop_coefficients()

        if not self._initialized:
            self.reset_phase(ts)
            return self._e2

        if (
            discontinuity
            or ts < self._t0
            or (ts - self._t1) > ClockDriftConstants.DLL_MAX_GAP_MULTIPLIER * self._nominal_period_s
        ):
            self.reset_phase(ts)
            return self._e2

        err_t = ts - self._t1
        self._t0 = self._t1
        self._t1 = self._t1 + self._b * err_t + self._e2
        self._e2 = max(ClockDriftConstants.DLL_MIN_PERIOD_S, self._e2 + self._c * err_t)
        return self._e2

    def estimate_progress(self, now_s: float) -> float:
        """Return clamped fractional progress within the active in-flight packet interval."""
        if not self._initialized:
            return ClockDriftConstants.DLL_FALLBACK_PROGRESS
        span = max(ClockDriftConstants.DLL_MIN_PERIOD_S, self._t1 - self._t0)
        frac = (float(now_s) - self._t0) / span
        return max(DspConstants.ZERO, min(ClockDriftConstants.DLL_MAX_PROGRESS, frac))

    def get_period_estimate_s(self) -> float:
        """Return filtered packet period duration in seconds."""
        return self._e2

    def get_packet_frames(self) -> int:
        """Return last observed producer packet size in source frames."""
        return self._packet_frames

    def is_initialized(self) -> bool:
        """Return True after the first packet timestamp has anchored the DLL."""
        return self._initialized
