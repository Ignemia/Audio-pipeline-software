"""Shared Capital_Snake_Case utilities for tests/test_dsp_math."""

import numpy as np

from src.audio import LoopbackClockSynchronizer, LoopbackPacket


def Clock_Run_Drift_Soak(
    ppm: float,
    duration_s: float = 25.0,
    src_sr: int = 48000,
    dst_sr: int = 48000,
    stall_s: tuple[float, float] = (0.0, 0.0),
) -> tuple[int, int, float, float, float]:
    """Run the loopback drift loop at ``ppm`` skew with 10 ms packets and 256-frame reads.

    Both sides are the service's own clock synchronizer.
    Between the two times of stall_s the producer delivers nothing. Returns underruns, hard
    skips, mean tracked ppm and mean fill error after 10 s, and the time of the last underrun.
    """
    try:
        rng = np.random.default_rng(123)
        pkt_frames = src_sr // 100
        unit_nom = 279

        clock = LoopbackClockSynchronizer(sample_rate=dst_sr, block_size=unit_nom)
        assert clock.m_configure(src_sr, dst_sr, unit_nom, pkt_frames).m_is_ok()

        true_pkt_period_s = float(pkt_frames) / (float(src_sr) * (1.0 + ppm * 1e-6))
        cons_period_s = 256.0 / 44100.0
        pkt_idx = 0
        next_pkt_t = true_pkt_period_s
        next_wake = next_pkt_t + float(rng.uniform(-0.0025, 0.0025))
        t_cons = cons_period_s

        underruns = 0
        last_underrun_s = -1.0
        ppm_samples: list[float] = []
        fill_errs: list[float] = []
        packet = np.zeros(pkt_frames, dtype=np.float32)
        out_dst = np.zeros(512, dtype=np.float32)

        for step in range(int(duration_s / cons_period_s)):
            while next_wake <= t_cons:
                if not stall_s[0] <= next_wake < stall_s[1]:
                    clock.m_ingest(LoopbackPacket(packet, m_arrival_s=next_wake))
                pkt_idx += 1
                next_pkt_t = float(pkt_idx + 1) * true_pkt_period_s
                next_wake = max(
                    next_wake + 0.001, next_pkt_t + float(rng.uniform(-0.0025, 0.0025))
                )

            out_cnt = -(-(step + 1) * 256 * dst_sr // 44100) + (-step * 256 * dst_sr // 44100)

            is_filled = clock.m_read_block(out_dst, out_cnt, t_cons).m_has_signal()
            state = clock.m_get_diagnostics()
            if state.m_underrun_count > underruns:
                underruns = state.m_underrun_count
                last_underrun_s = t_cons
            if is_filled and t_cons >= 10.0:
                ppm_samples.append(state.m_drift_ppm)
                fill_errs.append(state.m_fill_ms - state.m_target_fill_ms)
            t_cons += cons_period_s

        return (
            underruns,
            clock.m_get_diagnostics().m_hard_skip_count,
            float(np.mean(ppm_samples)),
            float(np.mean(fill_errs)),
            last_underrun_s,
        )
    except Exception:
        raise
    finally:
        pass
