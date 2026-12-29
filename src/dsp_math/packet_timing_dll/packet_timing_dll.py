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
    ) -> None:
        """Initialize 2nd-order DLL loop coefficients and state."""
        try:
            self.__m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
            self.__m_packet_frames: int = 1
            self.__m_nominal_period_s: float = DspConstants.ZERO
            self.__m_phase_gain: float = DspConstants.ZERO
            self.__m_period_gain: float = DspConstants.ZERO
            self.__m_period_start_s: float = DspConstants.ZERO
            self.__m_next_packet_s: float = DspConstants.ZERO
            self.__m_period_s: float = DspConstants.ZERO
            self.__m_initialized: bool = False
            if not self.m_configure(sample_rate=sample_rate, packet_frames=packet_frames):
                raise ValueError(f"Invalid rate {sample_rate} or packet size {packet_frames}")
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
            omega = (
                DspConstants.TWO_PI
                * ClockDriftConstants.DLL_BANDWIDTH_HZ
                * self.__m_nominal_period_s
            )
            self.__m_phase_gain = DspConstants.SQRT_TWO * omega
            self.__m_period_gain = omega * omega
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int, packet_frames: int) -> bool:
        """Configure source sample rate and nominal packet size."""
        try:
            self.__m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_packet_frames = max(1, packet_frames)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_reset_phase(self, timestamp_s: float) -> bool:
        """Re-anchor DLL phase onto timestamp_s and reset the period to nominal."""
        try:
            newest_s = float(timestamp_s)
            self.__m_period_s = max(ClockDriftConstants.DLL_MIN_PERIOD_S, self.__m_nominal_period_s)
            self.__m_period_start_s = newest_s
            self.__m_next_packet_s = newest_s + self.__m_period_s
            self.__m_initialized = True
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_restart_at(self, timestamp_s: float) -> float:
        """Follow the packets anew from this one; return the nominal period."""
        try:
            if not self.m_reset_phase(timestamp_s):
                raise ValueError(f"no phase at {timestamp_s}")
            return self.__m_period_s
        except Exception as exc:
            raise RuntimeError("PacketTimingDll restart failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear DLL initialization and restore nominal period estimate."""
        try:
            computed = self.__m_recompute_loop_coefficients()
            self.__m_period_start_s = DspConstants.ZERO
            self.__m_next_packet_s = self.__m_nominal_period_s
            self.__m_period_s = self.__m_nominal_period_s
            self.__m_initialized = False
            return computed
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
            newest_s = float(timestamp_s)
            count = max(1, packets)
            p_frames = max(1, round(packet_frames / count))
            if p_frames != self.__m_packet_frames:
                self.__m_packet_frames = p_frames
                if not self.__m_recompute_loop_coefficients():
                    raise ValueError("no loop for this packet size")
            if not self.__m_initialized:
                return self.__m_restart_at(newest_s)
            max_gap = ClockDriftConstants.DLL_MAX_GAP_MULTIPLIER * self.__m_nominal_period_s
            # Predicted time of the newest packet.
            due = self.__m_next_packet_s + (count - 1) * self.__m_period_s
            if (
                discontinuity
                or newest_s < self.__m_period_start_s
                or (newest_s - due) > max_gap
            ):
                return self.__m_restart_at(newest_s)
            err_t = newest_s - due
            self.__m_period_start_s = due
            # One update stands for `count` periods, so both loop gains grow with it.
            phase_step = min(DspConstants.UNITY, self.__m_phase_gain * count) * err_t
            self.__m_next_packet_s = due + phase_step + self.__m_period_s
            self.__m_period_s = max(
                ClockDriftConstants.DLL_MIN_PERIOD_S,
                self.__m_period_s + min(DspConstants.UNITY, self.__m_period_gain * count) * err_t,
            )
            return self.__m_period_s
        except Exception:
            return self.__m_nominal_period_s
        finally:
            pass

    def m_estimate_progress(self, now_s: float) -> float:
        """Return clamped fractional progress within active packet interval."""
        try:
            if not self.__m_initialized:
                return ClockDriftConstants.DLL_FALLBACK_PROGRESS
            span = max(
                ClockDriftConstants.DLL_MIN_PERIOD_S,
                self.__m_next_packet_s - self.__m_period_start_s,
            )
            frac = (float(now_s) - self.__m_period_start_s) / span
            return max(DspConstants.ZERO, min(ClockDriftConstants.DLL_MAX_PROGRESS, frac))
        except Exception:
            return ClockDriftConstants.DLL_FALLBACK_PROGRESS
        finally:
            pass

    def m_get_period_estimate_s(self) -> float:
        """Return filtered packet period duration in seconds."""
        try:
            return self.__m_period_s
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
