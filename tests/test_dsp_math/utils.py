"""Shared Capital_Snake_Case utilities for tests/test_dsp_math."""

import numpy as np

from src.audio.loopback_reference_service.utils import (
    Audio_Prime_Drift_If_Ready,
    Audio_Pull_Periodic_Resampled,
)
from src.audio.loopback_sync_constants import LoopbackSyncConstants
from src.dsp_math import (
    ClockDriftController,
    PacketTimingDll,
    SpscRingBuffer,
    VariableRateResampler,
)


def Clock_Run_Drift_Soak(
    ppm: float,
    duration_s: float = 25.0,
    src_sr: int = 48000,
    dst_sr: int = 48000,
    stall_s: tuple[float, float] = (0.0, 0.0),
) -> tuple[int, int, float, float, float]:
    """Run the loopback drift loop at ``ppm`` skew with 10 ms packets and 256-frame reads.

    The consumer side is the service's own prime and pull helpers over a real ring buffer.
    Between the two times of stall_s the producer delivers nothing. Returns underruns, hard
    skips, mean tracked ppm and mean fill error after 10 s, and the time of the last underrun.
    """
    try:
        rng = np.random.default_rng(123)
        pkt_frames = src_sr // 100
        unit_nom = 279

        ring = SpscRingBuffer(capacity=LoopbackSyncConstants.RING_CAPACITY)
        dll = PacketTimingDll(sample_rate=src_sr, packet_frames=pkt_frames)
        ctrl = ClockDriftController(
            src_rate=src_sr,
            dst_rate=dst_sr,
            unit_frames=unit_nom,
            packet_frames=pkt_frames,
        )
        resamp = VariableRateResampler(src_rate=src_sr, dst_rate=dst_sr)

        true_pkt_period_s = float(pkt_frames) / (float(src_sr) * (1.0 + ppm * 1e-6))
        cons_period_s = 256.0 / 44100.0
        pkt_idx = 0
        next_pkt_t = true_pkt_period_s
        next_wake = next_pkt_t + float(rng.uniform(-0.0025, 0.0025))
        t_cons = cons_period_s

        underruns = 0
        skips = 0
        last_underrun_s = -1.0
        unit = unit_nom
        ppm_samples: list[float] = []
        fill_errs: list[float] = []
        packet = np.zeros(pkt_frames, dtype=np.float32)
        scratch = np.zeros(2048, dtype=np.float32)
        out_dst = np.zeros(512, dtype=np.float32)

        for step in range(int(duration_s / cons_period_s)):
            while next_wake <= t_cons:
                if not stall_s[0] <= next_wake < stall_s[1]:
                    ring.m_write(packet)
                    dll.m_update(timestamp_s=next_wake, packet_frames=pkt_frames)
                pkt_idx += 1
                next_pkt_t = float(pkt_idx + 1) * true_pkt_period_s
                next_wake = max(
                    next_wake + 0.001, next_pkt_t + float(rng.uniform(-0.0025, 0.0025))
                )

            out_cnt = -(-(step + 1) * 256 * dst_sr // 44100) + (-step * 256 * dst_sr // 44100)

            if not ctrl.m_is_primed():
                primed, unit = Audio_Prime_Drift_If_Ready(
                    ring, ctrl, dll, src_sr, dst_sr, unit, pkt_frames, out_cnt, t_cons
                )
                if not primed:
                    t_cons += cons_period_s
                    continue

            _ok, underrun, hard_skip, scratch = Audio_Pull_Periodic_Resampled(
                ring, resamp, ctrl, dll, scratch, out_dst, out_cnt, t_cons, pkt_frames
            )
            if underrun:
                underruns += 1
                last_underrun_s = t_cons
            if hard_skip:
                skips += 1

            if t_cons >= 10.0:
                ppm_samples.append(ctrl.m_get_drift_ppm())
                fill_errs.append(ctrl.m_get_fill_ms() - ctrl.m_get_target_fill_ms())
            t_cons += cons_period_s

        return (
            underruns,
            skips,
            float(np.mean(ppm_samples)),
            float(np.mean(fill_errs)),
            last_underrun_s,
        )
    except Exception:
        raise
    finally:
        pass
