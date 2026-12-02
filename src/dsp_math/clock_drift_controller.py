"""Adriaensen (2012) sawtooth-free fill estimator and critically-damped Type-II PI clock-drift controller."""

import math

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.constants import DspConstants
from src.dsp_math.packet_timing_dll import PacketTimingDll


class ClockDriftController:
    """Computes continuous resampling ratio correction keeping speaker loopback lock-free & zero-slip."""

    def __init__(
        self,
        src_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        dst_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        unit_frames: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        packet_frames: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        self._src_rate: int = src_rate
        self._dst_rate: int = dst_rate
        self._unit_frames: int = max(1, int(unit_frames))
        self._packet_frames: int = max(1, int(packet_frames))
        self._jitter_guard_dst: float = DspConstants.ZERO
        self._target_fill_dst: float = float(self._unit_frames)
        self._prime_threshold_src: int = self._unit_frames
        self._z_int: float = DspConstants.ZERO
        self._delta_r: float = DspConstants.ZERO
        self._last_fill_dst: float = DspConstants.ZERO
        self._primed: bool = False
        self._primed_since_s: float = DspConstants.ZERO
        self.configure(
            src_rate=src_rate,
            dst_rate=dst_rate,
            unit_frames=unit_frames,
            packet_frames=packet_frames,
        )

    def configure(
        self,
        src_rate: int,
        dst_rate: int,
        unit_frames: int,
        packet_frames: int,
    ) -> ServiceResult[bool]:
        """Configure sample rates, consumer unit size, and causal fill targets."""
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

        self._src_rate = int(src_rate)
        self._dst_rate = int(dst_rate)
        self._unit_frames = max(1, int(unit_frames))
        self._packet_frames = max(1, int(packet_frames))

        rate_scale = float(self._dst_rate) / float(self._src_rate)
        pkt_dst = float(self._packet_frames) * rate_scale
        self._jitter_guard_dst = (
            ClockDriftConstants.JITTER_GUARD_MS / DspConstants.MS_PER_SEC
        ) * float(self._dst_rate)
        self._target_fill_dst = float(self._unit_frames) + self._jitter_guard_dst + pkt_dst
        prime_dst = (
            float(self._unit_frames)
            + self._jitter_guard_dst
            + ClockDriftConstants.HALF_FACTOR * pkt_dst
        )
        self._prime_threshold_src = max(1, int(math.ceil(prime_dst / rate_scale)))
        self.reset()
        return ServiceResult.ok(True, ClockDriftConstants.MSG_CONFIGURED)

    def get_target_fill_dst(self) -> float:
        """Return sawtooth-free target buffer fill expressed in destination samples."""
        return self._target_fill_dst

    def get_prime_threshold_src(self) -> int:
        """Return minimum queued source samples required before starting continuous pull."""
        return self._prime_threshold_src

    def is_primed(self) -> bool:
        """Return True once initial buffer prime has completed and loop control is active."""
        return self._primed

    def mark_primed(self, now_s: float) -> bool:
        """Enter active PI drift tracking mode anchored at now_s."""
        self._primed = True
        self._primed_since_s = float(now_s)
        self._last_fill_dst = self._target_fill_dst
        return True

    def clear_primed(self) -> bool:
        """Leave active control and freeze integrator until re-primed."""
        self._primed = False
        self._delta_r = DspConstants.ZERO
        return True

    def update(
        self,
        avail_src: int,
        resampler_queued_src: float,
        out_count: int,
        now_s: float,
        dll: PacketTimingDll,
    ) -> float:
        """Update critically-damped PI loop and return multiplicative ratio correction (1.0 + delta_r)."""
        now_val = float(now_s)
        rate_scale = float(self._dst_rate) / float(self._src_rate)
        frac_pkt = dll.estimate_progress(now_val)
        pkt_frames = dll.get_packet_frames() if dll.get_packet_frames() > 0 else self._packet_frames
        est_fill_dst = (
            float(avail_src)
            + frac_pkt * float(pkt_frames)
            + float(resampler_queued_src)
        ) * rate_scale
        self._last_fill_dst = est_fill_dst

        err_spl = est_fill_dst - self._target_fill_dst
        elapsed = max(DspConstants.ZERO, now_val - self._primed_since_s)
        bw = (
            ClockDriftConstants.PI_INIT_BANDWIDTH_HZ
            if elapsed < ClockDriftConstants.PI_INIT_DURATION_S
            else ClockDriftConstants.PI_STEADY_BANDWIDTH_HZ
        )
        wn = DspConstants.TWO_PI * bw
        kp = (ClockDriftConstants.SQRT_TWO * wn) / float(self._dst_rate)
        ki = (wn * wn) / float(self._dst_rate)
        tb = float(max(1, int(out_count))) / float(self._dst_rate)

        max_d = ClockDriftConstants.MAX_DRIFT_RATIO
        self._z_int = max(-max_d, min(max_d, self._z_int + ki * tb * err_spl))
        self._delta_r = max(-max_d, min(max_d, kp * err_spl + self._z_int))
        return DspConstants.UNITY + self._delta_r

    def get_drift_ppm(self) -> float:
        """Return tracked clock skew integral state in parts per million."""
        return self._z_int * ClockDriftConstants.PPM_SCALE

    def get_fill_ms(self) -> float:
        """Return latest sawtooth-free buffer fill estimate in milliseconds."""
        return (self._last_fill_dst * DspConstants.MS_PER_SEC) / float(self._dst_rate)

    def get_target_fill_ms(self) -> float:
        """Return target continuous fill level in milliseconds."""
        return (self._target_fill_dst * DspConstants.MS_PER_SEC) / float(self._dst_rate)

    def reset(self) -> bool:
        """Reset PI integrator, ratio delta, and prime state."""
        self._z_int = DspConstants.ZERO
        self._delta_r = DspConstants.ZERO
        self._last_fill_dst = DspConstants.ZERO
        self._primed = False
        self._primed_since_s = DspConstants.ZERO
        return True
