"""Unit tests for PacketTimingDll jitter rejection and discontinuity recovery."""

import numpy as np
import pytest

from src.dsp_math import ClockDriftConstants, PacketTimingDll


class TestPacketTimingDll:
    """Verifies Adriaensen (2005) 2nd-order timing DLL jitter rejection & recovery."""

    def test_constant_period_lock_and_progress_interpolation(self) -> None:
        """Verify constant-rate period convergence and clamped intra-packet interpolation."""
        try:
            dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
            assert dll.m_is_initialized() is False
            assert dll.m_estimate_progress(1.0) == ClockDriftConstants.DLL_FALLBACK_PROGRESS

            t = 10.0
            period = 0.0
            for _ in range(40):
                period = dll.m_update(timestamp_s=t, packet_frames=480)
                t += 0.010

            assert dll.m_is_initialized() is True
            assert abs(period - 0.010) < 1e-5
            last_pkt_t = t - 0.010
            assert abs(dll.m_estimate_progress(last_pkt_t + 0.005) - 0.5) < 0.05
            assert dll.m_estimate_progress(last_pkt_t - 0.05) == 0.0
            assert (
                dll.m_estimate_progress(last_pkt_t + 0.05)
                == ClockDriftConstants.DLL_MAX_PROGRESS
            )
        except Exception:
            raise
        finally:
            pass

    def test_rejects_random_os_wake_jitter_without_destabilizing_period(self) -> None:
        """Verify 2nd-order DLL rejects +-2.5 ms OS wake jitter."""
        try:
            rng = np.random.default_rng(7)
            dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
            true_period = 0.010 * (1.0 - 200e-6)
            periods: list[float] = []
            for idx in range(1500):
                jitter = float(rng.uniform(-0.0025, 0.0025))
                ts = idx * true_period + jitter
                p_est = dll.m_update(timestamp_s=ts, packet_frames=480)
                if idx >= 1000:
                    periods.append(p_est)

            mean_period = float(np.mean(periods))
            std_period = float(np.std(periods))
            assert abs(mean_period - true_period) < 1.5e-5
            assert std_period < 2.0e-5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("period_error", [0.005, -0.005])
    def test_learns_a_period_that_is_off_the_nominal_one(self, period_error: float) -> None:
        """Packets 0.5 % too far apart or too close, without jitter: the loop finds the period."""
        try:
            dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
            true_period = 0.010 * (1.0 + period_error)
            period = 0.0
            for idx in range(1500):
                period = dll.m_update(timestamp_s=idx * true_period, packet_frames=480)
            assert abs(period - true_period) < 2e-6, period
        except Exception:
            raise
        finally:
            pass

    def test_discontinuity_resets_phase_cleanly_without_corrupting_period(self) -> None:
        """Verify DATA_DISCONTINUITY re-anchors phase without distorting estimated period."""
        try:
            dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
            t = 1.0
            for _ in range(30):
                dll.m_update(timestamp_s=t, packet_frames=480)
                t += 0.010

            t += 0.250
            p_after = dll.m_update(timestamp_s=t, packet_frames=480, discontinuity=True)
            assert abs(p_after - 0.010) < 1e-4
            assert abs(dll.m_estimate_progress(t + 0.004) - 0.4) < 0.02
        except Exception:
            raise
        finally:
            pass

    def test_follows_a_changed_packet_size(self) -> None:
        """Packets twice as long: the period and the progress follow within 30 packets."""
        try:
            dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
            t = 1.0
            for _ in range(100):
                dll.m_update(timestamp_s=t, packet_frames=480)
                t += 0.010

            t += 0.010
            period = 0.0
            for _ in range(30):
                period = dll.m_update(timestamp_s=t, packet_frames=960)
                t += 0.020
            assert dll.m_get_packet_frames() == 960
            assert abs(period - 0.020) < 1e-4, period
            assert abs(dll.m_estimate_progress(t - 0.020 + 0.010) - 0.5) < 0.02
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("jump_s", [1.0, -5.0])
    def test_unflagged_gap_or_time_going_backwards_re_anchors(self, jump_s: float) -> None:
        """Without a discontinuity flag, such a jump restarts the phase at the new time."""
        try:
            dll = PacketTimingDll(sample_rate=48000, packet_frames=480)
            t = 10.0
            for _ in range(30):
                dll.m_update(timestamp_s=t, packet_frames=480)
                t += 0.010

            t += jump_s
            period = dll.m_update(timestamp_s=t, packet_frames=480)
            assert abs(period - 0.010) < 1e-6, period
            assert abs(dll.m_estimate_progress(t + 0.004) - 0.4) < 0.02
        except Exception:
            raise
        finally:
            pass
