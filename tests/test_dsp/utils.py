"""Shared Capital_Snake_Case utilities for tests/test_dsp."""

import math

import numpy as np

from src.dsp_math import ClockDriftController, PacketTimingDll, VariableRateResampler


def Aec_Make_Far_End_Signal(num_samples: int, seed: int = 42) -> np.ndarray:
    """Synthesize speech-like modulated broadband excitation for AEC tests."""
    try:
        rng = np.random.default_rng(seed)
        t = np.arange(num_samples, dtype=np.float32) / 48000.0
        env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 3.2 * t)
        noise = rng.normal(0.0, 0.25, size=num_samples).astype(np.float32)
        harm = 0.2 * np.sin(2.0 * math.pi * 240.0 * t) + 0.1 * np.sin(2.0 * math.pi * 680.0 * t)
        return ((noise + harm) * env).astype(np.float32)
    except Exception:
        raise
    finally:
        pass


def Aec_Apply_Sparse_Rir(ref: np.ndarray, delay_samples: int = 5280) -> np.ndarray:
    """Convolve far-end reference with a sparse delayed room impulse response."""
    try:
        h_len = delay_samples + 400
        h = np.zeros(h_len, dtype=np.float32)
        h[delay_samples] = 0.55
        h[delay_samples + 95] = -0.22
        h[delay_samples + 210] = 0.12
        conv = np.convolve(ref, h)[: len(ref)]
        return conv.astype(np.float32)
    except Exception:
        raise
    finally:
        pass


def Clock_Run_Drift_Soak(ppm: float, duration_s: float = 25.0) -> tuple[int, int, float, float]:
    """Run closed-loop clock-drift soak at ``ppm`` skew and return error/drift metrics."""
    try:
        rng = np.random.default_rng(123)
        src_sr = 48000
        dst_sr = 48000
        pkt_frames = 480
        unit_nom = 279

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

        avail_src = 0
        underruns = 0
        skips = 0
        ppm_samples: list[float] = []
        fill_errs: list[float] = []
        phase_44 = 0
        dummy_src = np.zeros(2048, dtype=np.float32)
        out_dst = np.zeros(512, dtype=np.float32)

        steps = int(duration_s / cons_period_s)
        for _ in range(steps):
            while next_wake <= t_cons:
                avail_src += pkt_frames
                dll.m_update(timestamp_s=next_wake, packet_frames=pkt_frames)
                pkt_idx += 1
                next_pkt_t = float(pkt_idx + 1) * true_pkt_period_s
                next_wake = max(
                    next_wake + 0.001, next_pkt_t + float(rng.uniform(-0.0025, 0.0025))
                )

            num = 256 * 160 - phase_44
            out_cnt = (num + 146) // 147
            phase_44 = (phase_44 + out_cnt * 147) - 256 * 160

            if not ctrl.m_is_primed():
                if dll.m_is_initialized() and avail_src >= ctrl.m_get_prime_threshold_src():
                    ctrl.m_mark_primed(t_cons)
                else:
                    t_cons += cons_period_s
                    continue

            ratio_corr = ctrl.m_update(
                avail_src=avail_src,
                resampler_queued_src=resamp.m_get_queued_src_samples(),
                out_count=out_cnt,
                now_s=t_cons,
                dll=dll,
            )
            need = resamp.m_needed_source_samples(out_cnt, ratio_corr)
            if avail_src < need:
                underruns += 1
                ctrl.m_clear_primed()
            else:
                avail_src -= need
                resamp.m_synthesize_into(dummy_src[:need], out_dst, out_cnt, ratio_corr)
                if avail_src > 4096:
                    skips += 1
                    avail_src = ctrl.m_get_prime_threshold_src()

            if t_cons >= 10.0:
                ppm_samples.append(ctrl.m_get_drift_ppm())
                fill_errs.append(ctrl.m_get_fill_ms() - ctrl.m_get_target_fill_ms())
            t_cons += cons_period_s

        return (
            underruns,
            skips,
            float(np.mean(ppm_samples)),
            float(np.mean(fill_errs)),
        )
    except Exception:
        raise
    finally:
        pass
