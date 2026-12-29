"""Adriaensen (2012) sawtooth-free fill estimator and Type-II PI clock-drift controller."""

import math

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class ClockDriftController:
    """Computes continuous resampling ratio correction keeping loopback zero-slip."""

    def __init__(
        self,
        src_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        dst_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        unit_frames: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        packet_frames: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        """Initialize clock-drift PI controller."""
        try:
            self.__m_src_rate: int = src_rate
            self.__m_dst_rate: int = dst_rate
            self.__m_unit_frames: int = max(1, unit_frames)
            self.__m_packet_frames: int = max(1, packet_frames)
            self.__m_jitter_guard_dst: float = DspConstants.ZERO
            self.__m_target_fill_dst: float = float(self.__m_unit_frames)
            self.__m_prime_threshold_src: int = self.__m_unit_frames
            self.__m_z_int: float = DspConstants.ZERO
            self.__m_last_fill_dst: float = DspConstants.ZERO
            self.__m_primed: bool = False
            self.__m_primed_since_s: float = DspConstants.ZERO
            configured = self.m_configure(
                src_rate=src_rate,
                dst_rate=dst_rate,
                unit_frames=unit_frames,
                packet_frames=packet_frames,
            )
            if configured.m_is_err():
                raise ValueError(configured.m_get_message())
        except Exception as exc:
            raise RuntimeError("Failed to initialize ClockDriftController") from exc
        finally:
            pass

    def m_configure(
        self,
        src_rate: int,
        dst_rate: int,
        unit_frames: int,
        packet_frames: int,
    ) -> ServiceResult[bool]:
        """Configure sample rates, consumer unit size, and causal fill targets."""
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
            self.__m_unit_frames = max(1, unit_frames)
            self.__m_packet_frames = max(1, packet_frames)
            rate_scale = float(self.__m_dst_rate) / float(self.__m_src_rate)
            pkt_dst = float(self.__m_packet_frames) * rate_scale
            self.__m_jitter_guard_dst = (
                ClockDriftConstants.JITTER_GUARD_MS / DspBaseConstants.MS_PER_SEC
            ) * float(self.__m_dst_rate)
            self.__m_target_fill_dst = (
                float(self.__m_unit_frames) + self.__m_jitter_guard_dst + pkt_dst
            )
            prime_dst = (
                float(self.__m_unit_frames)
                + self.__m_jitter_guard_dst
                + DspConstants.HALF * pkt_dst
            )
            self.__m_prime_threshold_src = max(1, math.ceil(prime_dst / rate_scale))
            self.m_reset()
            return ServiceResult.s_Ok(True, ClockDriftConstants.MSG_CONFIGURED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_get_target_fill_dst(self) -> float:
        """Return sawtooth-free target buffer fill in destination samples."""
        try:
            return self.__m_target_fill_dst
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_prime_threshold_src(self) -> int:
        """Return minimum queued source samples required before continuous pull."""
        try:
            return self.__m_prime_threshold_src
        except Exception:
            return 1
        finally:
            pass

    def m_is_primed(self) -> bool:
        """Return True once initial buffer prime has completed."""
        try:
            return self.__m_primed
        except Exception:
            return False
        finally:
            pass

    def m_mark_primed(self, now_s: float) -> bool:
        """Enter active PI drift tracking mode anchored at now_s."""
        try:
            self.__m_primed = True
            self.__m_primed_since_s = float(now_s)
            self.__m_last_fill_dst = self.__m_target_fill_dst
            return True
        except Exception:
            return False
        finally:
            pass

    def m_clear_primed(self) -> bool:
        """Leave active control and freeze integrator until re-primed."""
        try:
            self.__m_primed = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update(
        self,
        avail_src: int,
        resampler_queued_src: float,
        out_count: int,
        now_s: float,
        packet_progress: float,
        packet_frames: int,
    ) -> float:
        """Update critically-damped PI loop and return ratio correction (1 + delta_r).

        packet_progress and packet_frames come from the producer's timing loop: the part of the
        current packet that has passed, and its size in source frames (0: the configured size).
        """
        try:
            now_val = float(now_s)
            rate_scale = float(self.__m_dst_rate) / float(self.__m_src_rate)
            pkt_frames = packet_frames if packet_frames > 0 else self.__m_packet_frames
            est_fill_dst = (
                float(avail_src)
                + packet_progress * float(pkt_frames)
                + float(resampler_queued_src)
            ) * rate_scale
            self.__m_last_fill_dst = est_fill_dst
            err_spl = est_fill_dst - self.__m_target_fill_dst
            elapsed = max(DspConstants.ZERO, now_val - self.__m_primed_since_s)
            bandwidth_hz = (
                ClockDriftConstants.PI_INIT_BANDWIDTH_HZ
                if elapsed < ClockDriftConstants.PI_INIT_DURATION_S
                else ClockDriftConstants.PI_STEADY_BANDWIDTH_HZ
            )
            natural_rad_s = DspConstants.TWO_PI * bandwidth_hz
            proportional_gain = (DspConstants.SQRT_TWO * natural_rad_s) / float(self.__m_dst_rate)
            integral_gain = (natural_rad_s * natural_rad_s) / float(self.__m_dst_rate)
            block_s = float(max(1, out_count)) / float(self.__m_dst_rate)
            max_d = ClockDriftConstants.MAX_DRIFT_RATIO
            integral = self.__m_z_int + integral_gain * block_s * err_spl
            self.__m_z_int = max(-max_d, min(max_d, integral))
            delta_r = max(-max_d, min(max_d, proportional_gain * err_spl + self.__m_z_int))
            return DspConstants.UNITY + delta_r
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_get_drift_ppm(self) -> float:
        """Return tracked clock skew integral state in parts per million."""
        try:
            return self.__m_z_int * ClockDriftConstants.PPM_SCALE
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_fill_ms(self) -> float:
        """Return latest sawtooth-free buffer fill estimate in milliseconds."""
        try:
            return DspUnitConverter.s_SamplesToMs(self.__m_last_fill_dst, self.__m_dst_rate)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_target_fill_ms(self) -> float:
        """Return target continuous fill level in milliseconds."""
        try:
            return DspUnitConverter.s_SamplesToMs(self.__m_target_fill_dst, self.__m_dst_rate)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset PI integrator, ratio delta, and prime state."""
        try:
            self.__m_z_int = DspConstants.ZERO
            self.__m_last_fill_dst = DspConstants.ZERO
            self.__m_primed = False
            self.__m_primed_since_s = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass
