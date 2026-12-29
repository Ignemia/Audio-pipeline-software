"""Loopback clock/ASRC synchronization helpers."""

import numpy as np

from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.loopback_packet import LoopbackPacket
from src.audio.loopback_sync_constants import LoopbackSyncConstants
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_math import (
    ClockDriftConstants,
    ClockDriftController,
    DspConstants,
    PacketTimingDll,
    ScratchBuffer,
    SpscRingBuffer,
    VariableRateResampler,
)


def Audio_Resolve_Qpc_Timestamp(
    pkt: LoopbackPacket,
    anchored: bool,
    offset_s: float,
) -> tuple[float, bool, float]:
    """Align hardware QPC timestamp onto local monotonic perf_counter domain."""
    try:
        if pkt.m_qpc_ns > 0 and pkt.m_arrival_s > DspConstants.ZERO:
            qpc_s = float(pkt.m_qpc_ns) * WasapiLoopbackConstants.NS_TO_SEC
            if not anchored:
                new_offset = qpc_s - pkt.m_arrival_s
                return (qpc_s - new_offset, True, new_offset)
            local_qpc = qpc_s - offset_s
            new_offset = offset_s
            if abs(local_qpc - pkt.m_arrival_s) > LoopbackSyncConstants.QPC_REANCHOR_DRIFT_S:
                new_offset = qpc_s - pkt.m_arrival_s
            return (qpc_s - new_offset, True, new_offset)
        return (pkt.m_effective_timestamp_s(), anchored, offset_s)
    except Exception:
        return (DspConstants.ZERO, anchored, offset_s)
    finally:
        pass


def Audio_Resolve_Friendly_Name(devices: list[LoopbackDeviceInfo], endpoint_id: str) -> str:
    """Resolve user-friendly device label from discovered render endpoints."""
    try:
        for dev in devices:
            if endpoint_id == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID and dev.m_is_default():
                return dev.m_get_name()
            if dev.m_get_endpoint_id() == endpoint_id:
                return dev.m_get_name()
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
    except Exception:
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
    finally:
        pass


def Audio_Prime_Drift_If_Ready(
    ring: SpscRingBuffer,
    drift_ctrl: ClockDriftController,
    timing_dll: PacketTimingDll,
    src_rate: int,
    target_rate: int,
    unit_frames: int,
    default_packet_frames: int,
    count: int,
    now_s: float,
) -> tuple[bool, int]:
    """Ensure drift controller has enough buffered samples before ASRC begins."""
    try:
        next_unit = unit_frames
        if count > next_unit:
            next_unit = count
            drift_ctrl.m_configure(
                src_rate=src_rate,
                dst_rate=target_rate,
                unit_frames=next_unit,
                packet_frames=default_packet_frames,
            )
        prime_thr = drift_ctrl.m_get_prime_threshold_src()
        avail = ring.m_available_read()
        if not timing_dll.m_is_initialized() or avail < prime_thr:
            return (False, next_unit)

        rate_scale = float(target_rate) / float(src_rate)
        pkt_src = (
            timing_dll.m_get_packet_frames()
            if timing_dll.m_get_packet_frames() > 0
            else default_packet_frames
        )
        desired_avail = round(
            (drift_ctrl.m_get_target_fill_dst() / rate_scale)
            - timing_dll.m_estimate_progress(now_s) * float(pkt_src)
        )
        max_start_avail = max(prime_thr, desired_avail + (pkt_src // 2))
        if avail > max_start_avail:
            trim = avail - max(prime_thr, desired_avail)
            if trim > 0:
                ring.m_skip(trim)
        drift_ctrl.m_mark_primed(now_s)
        return (True, next_unit)
    except Exception:
        return (False, unit_frames)
    finally:
        pass


def Audio_Pull_Periodic_Resampled(
    ring: SpscRingBuffer,
    resampler: VariableRateResampler,
    drift_ctrl: ClockDriftController,
    timing_dll: PacketTimingDll,
    src_scratch: np.ndarray,
    dst: np.ndarray,
    count: int,
    now_s: float,
    packet_frames_default: int,
) -> tuple[bool, bool, bool, np.ndarray]:
    """Synthesize clock-drift-compensated block; returns (ok, underrun, hard_skip, scratch)."""
    try:
        avail = ring.m_available_read()
        ratio_corr = drift_ctrl.m_update(
            avail_src=avail,
            resampler_queued_src=resampler.m_get_queued_src_samples(),
            out_count=count,
            now_s=now_s,
            packet_progress=timing_dll.m_estimate_progress(now_s),
            packet_frames=timing_dll.m_get_packet_frames(),
        )
        need = resampler.m_needed_source_samples(count, ratio_corr)
        if avail < need:
            drift_ctrl.m_clear_primed()
            resampler.m_reset()
            dst[:count] = DspConstants.ZERO
            return (False, True, False, src_scratch)

        scratch = ScratchBuffer.s_Ensure(src_scratch, need)
        if need > 0:
            ring.m_read_into(scratch[:need])
        resampler.m_synthesize_into(scratch[:need], dst[:count], count, ratio_corr=ratio_corr)

        pkt_frames = (
            timing_dll.m_get_packet_frames()
            if timing_dll.m_get_packet_frames() > 0
            else packet_frames_default
        )
        emerg_max = max(
            ClockDriftConstants.EMERGENCY_MIN_SAMPLES,
            ClockDriftConstants.EMERGENCY_HIGH_MULT * pkt_frames,
        )
        post_avail = ring.m_available_read()
        hard_skip = False
        if post_avail > emerg_max:
            keep = min(post_avail, drift_ctrl.m_get_prime_threshold_src())
            ring.m_skip(post_avail - keep)
            hard_skip = True
        return (True, False, hard_skip, scratch)
    except Exception:
        dst[:count] = DspConstants.ZERO
        return (False, False, False, src_scratch)
    finally:
        pass


def Audio_Pull_Unperiodic_Compat(
    ring: SpscRingBuffer,
    resampler: VariableRateResampler,
    src_scratch: np.ndarray,
    dst: np.ndarray,
    count: int,
    block_size: int,
) -> tuple[bool, np.ndarray]:
    """Immediate-read compatibility path for unperiodic mock streams with ASRC."""
    try:
        if resampler.m_is_unity_passthrough_ready(DspConstants.UNITY):
            avail = ring.m_available_read()
            if avail < count:
                dst[:count] = DspConstants.ZERO
                return (False, src_scratch)
            unit = max(count, block_size)
            max_queued = LoopbackSyncConstants.MAX_FILL_BLOCKS * unit
            if avail > max_queued:
                target_queued = max(count, LoopbackSyncConstants.TARGET_FILL_BLOCKS * unit)
                ring.m_skip(avail - target_queued)
            scratch = ScratchBuffer.s_Ensure(src_scratch, count)
            ring.m_read_into(scratch[:count])
            resampler.m_passthrough_into(scratch[:count], dst[:count], count)
            return (True, scratch)

        need = resampler.m_needed_source_samples(count, DspConstants.UNITY)
        avail = ring.m_available_read()
        if avail < need:
            dst[:count] = DspConstants.ZERO
            return (False, src_scratch)
        scratch = ScratchBuffer.s_Ensure(src_scratch, need)
        if need > 0:
            ring.m_read_into(scratch[:need])
        resampler.m_synthesize_into(
            scratch[:need], dst[:count], count, ratio_corr=DspConstants.UNITY
        )
        return (True, scratch)
    except Exception:
        dst[:count] = DspConstants.ZERO
        return (False, src_scratch)
    finally:
        pass
