"""Adriaensen (2005) 2nd-order critically-damped Delay-Locked Loop."""

from src.dsp_core import DspBaseConstants
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants


class PacketTimingDll:
    """Smooths noisy packet arrival times into a clean local clock model."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        packet_frames: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        bandwidth_hz: float = ClockDriftConstants.DLL_BANDWIDTH_HZ,
    ) -> None:
        """Initialize 2nd-order DLL loop coefficients and state."""
        try:
            self.__m_sample_rate: int = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_packet_frames: int = max(1, packet_frames)
            self.__m_bandwidth_hz: float = max(
                ClockDriftConstants.DLL_MIN_PERIOD_S, float(bandwidth_hz)
            )
            self.__m_nominal_period_s: float = (
                float(self.__m_packet_frames) / float(self.__m_sample_rate)
            )
            self.__m_b: float = DspConstants.ZERO
            self.__m_c: float = DspConstants.ZERO
            self.__m_t0: float = DspConstants.ZERO
            self.__m_t1: float = DspConstants.ZERO
            self.__m_e2: float = self.__m_nominal_period_s
            self.__m_initialized: bool = False
            self.m_configure(
                sample_rate=self.__m_sample_rate,
                packet_frames=self.__m_packet_frames,
                bandwidth_hz=self.__m_bandwidth_hz,
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize PacketTimingDll") from exc
        finally:
            pass

    def __m_recompute_loop_coefficients(self) -> bool:
        """Compute critically-damped (zeta = sqrt(2)/2) 2nd-order DLL loop coefficients."""
        try:
            self.__m_nominal_period_s = max(
                ClockDriftConstants.DLL_MIN_PERIOD_S,
                float(self.__m_packet_frames) / float(self.__m_sample_rate),
            )
            omega = DspConstants.TWO_PI * self.__m_bandwidth_hz * self.__m_nominal_period_s
            self.__m_b = ClockDriftConstants.SQRT_TWO * omega
            self.__m_c = omega * omega
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        packet_frames: int,
        bandwidth_hz: float = ClockDriftConstants.DLL_BANDWIDTH_HZ,
    ) -> bool:
        """Configure source sample rate, nominal packet size, and DLL bandwidth in Hz."""
        try:
            self.__m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_packet_frames = max(1, packet_frames)
            self.__m_bandwidth_hz = max(
                ClockDriftConstants.DLL_MIN_PERIOD_S, float(bandwidth_hz)
            )
            self.__m_recompute_loop_coefficients()
            self.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset_phase(self, timestamp_s: float) -> bool:
        """Re-anchor DLL phase cleanly onto timestamp_s while keeping period model safe."""
        try:
            ts = float(timestamp_s)
            self.__m_e2 = max(ClockDriftConstants.DLL_MIN_PERIOD_S, self.__m_nominal_period_s)
            self.__m_t0 = ts
            self.__m_t1 = ts + self.__m_e2
            self.__m_initialized = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear DLL initialization and restore nominal period estimate."""
        try:
            self.__m_recompute_loop_coefficients()
            self.__m_t0 = DspConstants.ZERO
            self.__m_t1 = self.__m_nominal_period_s
            self.__m_e2 = self.__m_nominal_period_s
            self.__m_initialized = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update(
        self,
        timestamp_s: float,
        packet_frames: int,
        discontinuity: bool = False,
        packets: int = 1,
    ) -> float:
        """Update DLL state on packet receipt and return filtered period estimate in s.

        packet_frames are all frames of the packets received since the last call, timestamp_s
        is the time of the newest one. The estimate stays the duration of ONE packet.
        """
        try:
            ts = float(timestamp_s)
            count = max(1, packets)
            p_frames = max(1, round(packet_frames / count))
            if p_frames != self.__m_packet_frames:
                self.__m_packet_frames = p_frames
                self.__m_recompute_loop_coefficients()
            if not self.__m_initialized:
                self.m_reset_phase(ts)
                return self.__m_e2
            max_gap = ClockDriftConstants.DLL_MAX_GAP_MULTIPLIER * self.__m_nominal_period_s
            due = self.__m_t1 + (count - 1) * self.__m_e2  # prediction for the newest packet
            if discontinuity or ts < self.__m_t0 or (ts - due) > max_gap:
                self.m_reset_phase(ts)
                return self.__m_e2
            err_t = ts - due
            self.__m_t0 = due
            # One update stands for `count` periods, so both loop gains grow with it.
            self.__m_t1 = due + min(DspConstants.UNITY, self.__m_b * count) * err_t + self.__m_e2
            self.__m_e2 = max(
                ClockDriftConstants.DLL_MIN_PERIOD_S,
                self.__m_e2 + min(DspConstants.UNITY, self.__m_c * count) * err_t,
            )
            return self.__m_e2
        except Exception:
            return self.__m_nominal_period_s
        finally:
            pass

    def m_estimate_progress(self, now_s: float) -> float:
        """Return clamped fractional progress within active packet interval."""
        try:
            if not self.__m_initialized:
                return ClockDriftConstants.DLL_FALLBACK_PROGRESS
            span = max(ClockDriftConstants.DLL_MIN_PERIOD_S, self.__m_t1 - self.__m_t0)
            frac = (float(now_s) - self.__m_t0) / span
            return max(DspConstants.ZERO, min(ClockDriftConstants.DLL_MAX_PROGRESS, frac))
        except Exception:
            return ClockDriftConstants.DLL_FALLBACK_PROGRESS
        finally:
            pass

    def m_get_period_estimate_s(self) -> float:
        """Return filtered packet period duration in seconds."""
        try:
            return self.__m_e2
        except Exception:
            return self.__m_nominal_period_s
        finally:
            pass

    def m_get_packet_frames(self) -> int:
        """Return last observed producer packet size in source frames."""
        try:
            return self.__m_packet_frames
        except Exception:
            return 1
        finally:
            pass

    def m_is_initialized(self) -> bool:
        """Return True after first packet timestamp has anchored the DLL."""
        try:
            return self.__m_initialized
        except Exception:
            return False
        finally:
            pass
