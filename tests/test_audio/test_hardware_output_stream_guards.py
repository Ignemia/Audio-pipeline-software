"""HardwareOutputStreamService stall guards: prime trim, anti-windup, re-prime, hard skip (21-002A).

Guards follow docs/dsp_research/loopback_clock_sync.md section 4.
"""

import numpy as np

from src.audio import HardwareOutputStreamService, MasterOutputConstants, OutputSinkJsonKeys
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

CLOCK = VirtualClock()
RATE = 48000
BLOCK = 128
DEV = 480
K = MasterOutputConstants


class TestHardwareOutputStreamGuards:
    """Startup and stall behaviour of the producer-side output ASRC."""

    @staticmethod
    def s_Open() -> HardwareOutputStreamService:
        """Open a service on a mock stream at the engine rate."""
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()
            return svc
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_CallsUntilUnderrun(svc: HardwareOutputStreamService) -> int:
        """Drain with device callbacks and no new audio; return calls until the next underrun."""
        try:
            out = np.zeros((DEV, 2), dtype=np.float32)
            start = svc.m_get_status_dict()[OutputSinkJsonKeys.UNDERRUNS]
            calls = 0
            while svc.m_get_status_dict()[OutputSinkJsonKeys.UNDERRUNS] == start and calls < 1000:
                svc.m_audio_callback(out, DEV, None, None)
                calls += 1
            return calls
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Run(
        svc: HardwareOutputStreamService, seconds: float, stall: tuple[float, float], device: bool
    ) -> float:
        """Interleave pushes and device callbacks; return max |drift| ppm from the stall onward.

        In the stall window the stalled side does nothing; a stalled producer then catches up.
        """
        try:
            out = np.zeros((DEV, 2), dtype=np.float32)
            blk = np.full(BLOCK, 0.1, dtype=np.float32)
            t_push, t_cb, worst = 0.0, 0.0, 0.0
            while t_cb < seconds:
                stalled = stall[0] <= t_cb < stall[0] + stall[1]
                if t_push <= t_cb and (device or not stalled):
                    CLOCK.m_set(max(t_push, t_cb - DEV / RATE))
                    svc.m_push_block(blk)
                    t_push += BLOCK / RATE
                    continue
                if not (device and stalled):
                    CLOCK.m_set(t_cb)
                    svc.m_audio_callback(out, DEV, None, None)
                t_cb += DEV / RATE
                if t_cb >= stall[0]:
                    drift = abs(float(svc.m_get_status_dict()[OutputSinkJsonKeys.DRIFT_PPM]))
                    worst = max(worst, drift)
            return worst
        except Exception:
            raise
        finally:
            pass

    def test_priming_trims_backlog_to_target_level(self) -> None:
        """T-HOS-09: a 107 ms backlog before the first callback is trimmed to the priming level."""
        try:
            svc = self.s_Open()
            for _ in range(40):
                svc.m_push_block(np.full(BLOCK, 0.1, dtype=np.float32))
            level = round(RATE * K.TARGET_FILL_MS / 1000.0) + (DEV + BLOCK) // 2
            assert self.s_CallsUntilUnderrun(svc) == level // DEV + 1
        except Exception:
            raise
        finally:
            pass

    def test_integrator_held_while_unprimed(self) -> None:
        """T-HOS-10: pushes into an unprimed ring do not wind the drift integrator (anti-windup)."""
        try:
            svc = self.s_Open()
            for _ in range(100):
                svc.m_push_block(np.full(BLOCK, 0.1, dtype=np.float32))
            assert float(svc.m_get_status_dict()[OutputSinkJsonKeys.DRIFT_PPM]) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_producer_stall_reprimes_without_windup(self) -> None:
        """T-HOS-11: a 60 ms DSP stall underruns once, re-primes at target, drift stays small."""
        try:
            svc = self.s_Open()
            worst = self.s_Run(svc, 5.0, (3.0, 0.06), device=False)
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 1, status
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 0, status
            assert worst < 400.0, worst
            assert abs(float(status[OutputSinkJsonKeys.FILL_MS]) - K.TARGET_FILL_MS) < 3.0, status
            assert self.s_CallsUntilUnderrun(svc) <= 4
        except Exception:
            raise
        finally:
            pass

    def test_device_stall_hard_skip_restores_latency(self) -> None:
        """T-HOS-12: a 150 ms device stall over-fills the ring; one hard skip trims it back."""
        try:
            svc = self.s_Open()
            worst = self.s_Run(svc, 5.0, (3.0, 0.15), device=True)
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 1, status
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, status
            assert worst < 1000.0, worst
            assert self.s_CallsUntilUnderrun(svc) <= 4
        except Exception:
            raise
        finally:
            pass

    def test_commensurate_periods_track_true_drift(self) -> None:
        """T-HOS-13 (KD-010): 10 ms mic bursts vs 10 ms device reads at +200 ppm, 40 s.

        The raw push-time fill aliases the read sawtooth (drift error ~1300 ppm); the timestamped
        estimate tracks the true skew (post-read margin: scratchpad sim, plan §3).
        """
        try:
            svc = self.s_Open()
            ppm = 200.0
            out = np.zeros((DEV, 2), dtype=np.float32)
            blk = np.full(BLOCK, 0.1, dtype=np.float32)
            t_in = 0.010
            dev_rate = RATE * (1.0 + ppm * 1e-6)
            t_mic, n_cb, acc = t_in * 0.37, 1, 0.0
            t_cb = DEV / dev_rate
            worst = 0.0
            while t_cb < 40.0:
                if t_mic <= t_cb:
                    CLOCK.m_set(t_mic)
                    acc += t_in * RATE
                    while acc >= BLOCK:
                        svc.m_push_block(blk)
                        acc -= BLOCK
                    t_mic += t_in
                    continue
                CLOCK.m_set(t_cb)
                svc.m_audio_callback(out, DEV, None, None)
                n_cb += 1
                t_cb = n_cb * DEV / dev_rate
                if t_cb > 15.0:
                    status = svc.m_get_status_dict()
                    worst = max(worst, abs(float(status[OutputSinkJsonKeys.DRIFT_PPM]) + ppm))
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, status
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 0, status
            assert worst < 50.0, worst
        except Exception:
            raise
        finally:
            pass
