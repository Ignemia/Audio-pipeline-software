"""Unit and 30-second clock-drift soak tests for PacketTimingDll and ClockDriftController."""

import numpy as np

from src.dsp_math import (
    ClockDriftConstants,
    ClockDriftController,
    PacketTimingDll,
    VariableRateResampler,
)


class TestPacketTimingDll:
    """Verifies Adriaensen (2005) 2nd-order timing DLL jitter rejection and discontinuity recovery.
    """

    def test_constant_period_lock_and_progress_interpolation(self) -> None:
        dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
        assert dll.is_initialized() is False
        assert dll.estimate_progress(1.0) == ClockDriftConstants.DLL_FALLBACK_PROGRESS

        t = 10.0
        for _ in range(40):
            period = dll.update(timestamp_s=t, packet_frames=480)
            t += 0.010

        assert dll.is_initialized() is True
        assert abs(period - 0.010) < 1e-5
        last_pkt_t = t - 0.010
        assert abs(dll.estimate_progress(last_pkt_t + 0.005) - 0.5) < 0.05
        assert dll.estimate_progress(last_pkt_t - 0.05) == 0.0
        assert dll.estimate_progress(last_pkt_t + 0.05) == ClockDriftConstants.DLL_MAX_PROGRESS

    def test_rejects_random_os_wake_jitter_without_destabilizing_period(self) -> None:
        rng = np.random.default_rng(7)
        dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
        true_period = 0.010 * (1.0 - 200e-6)  # +200 ppm faster clock
        periods: list[float] = []
        for idx in range(1500):
            jitter = float(rng.uniform(-0.0025, 0.0025))
            ts = idx * true_period + jitter
            p_est = dll.update(timestamp_s=ts, packet_frames=480)
            if idx >= 1000:
                periods.append(p_est)

        mean_period = float(np.mean(periods))
        std_period = float(np.std(periods))
        assert abs(mean_period - true_period) < 1.5e-5
        assert std_period < 2.0e-5

    def test_discontinuity_resets_phase_cleanly_without_corrupting_period(self) -> None:
        dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
        t = 1.0
        for _ in range(30):
            dll.update(timestamp_s=t, packet_frames=480)
            t += 0.010

        # Simulate 250 ms Windows gap + DATA_DISCONTINUITY flag
        t += 0.250
        p_after = dll.update(timestamp_s=t, packet_frames=480, discontinuity=True)
        assert abs(p_after - 0.010) < 1e-4
        assert abs(dll.estimate_progress(t + 0.004) - 0.4) < 0.02


class TestClockDriftController:
    """Verifies Adriaensen (2012) sawtooth-free PI controller across +-500 ppm clock skew."""

    @classmethod
    def _run_drift_soak(cls, ppm: float, duration_s: float = 25.0) -> tuple[int, int, float, float]:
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
                dll.update(timestamp_s=next_wake, packet_frames=pkt_frames)
                pkt_idx += 1
                next_pkt_t = float(pkt_idx + 1) * true_pkt_period_s
                next_wake = max(next_wake + 0.001, next_pkt_t + float(rng.uniform(-0.0025, 0.0025)))

            num = 256 * 160 - phase_44
            out_cnt = (num + 146) // 147
            phase_44 = (phase_44 + out_cnt * 147) - 256 * 160

            if not ctrl.is_primed():
                if dll.is_initialized() and avail_src >= ctrl.get_prime_threshold_src():
                    ctrl.mark_primed(t_cons)
                else:
                    t_cons += cons_period_s
                    continue

            ratio_corr = ctrl.update(
                avail_src=avail_src,
                resampler_queued_src=resamp.get_queued_src_samples(),
                out_count=out_cnt,
                now_s=t_cons,
                dll=dll,
            )
            need = resamp.needed_source_samples(out_cnt, ratio_corr)
            if avail_src < need:
                underruns += 1
                ctrl.clear_primed()
            else:
                avail_src -= need
                resamp.synthesize_into(dummy_src[:need], out_dst, out_cnt, ratio_corr)
                if avail_src > 4096:
                    skips += 1
                    avail_src = ctrl.get_prime_threshold_src()

            if t_cons >= 10.0:
                ppm_samples.append(ctrl.get_drift_ppm())
                fill_errs.append(ctrl.get_fill_ms() - ctrl.get_target_fill_ms())
            t_cons += cons_period_s

        return (
            underruns,
            skips,
            float(np.mean(ppm_samples)),
            float(np.mean(fill_errs)),
        )

    def test_converges_cleanly_across_negative_and_positive_crystal_skews(self) -> None:
        for true_ppm in (0.0, 50.0, -50.0, 200.0, -200.0, 500.0, -500.0):
            ur, sk, tracked_ppm, mean_fill_err_ms = self._run_drift_soak(true_ppm)
            assert ur == 0, f"Unexpected underrun at {true_ppm} ppm"
            assert sk == 0, f"Unexpected skip at {true_ppm} ppm"
            assert abs(tracked_ppm - true_ppm) < 12.0, (
                f"Expected ~{true_ppm} ppm, tracked {tracked_ppm:.2f} ppm"
            )
            assert abs(mean_fill_err_ms) < 0.25

    def test_invalid_sample_rate_returns_error_result(self) -> None:
        ctrl = ClockDriftController()
        res = ctrl.configure(src_rate=1000, dst_rate=48000, unit_frames=128, packet_frames=480)
        assert res.is_err() is True
