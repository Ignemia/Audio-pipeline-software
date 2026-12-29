"""HardwareOutputStreamService hard skip with long pushes (21-002A review, finding 2).

The emergency limit n + max(4096, 8 * push) exceeds the 16384-sample ring once push >= ~2048, so
the ring overran instead of trimming. It is now clamped to capacity - push and never drops below
level + push + n (docs/dsp_research/loopback_clock_sync.md section 4).
"""

from typing import Any

import numpy as np

from src.audio import HardwareOutputStreamService, MasterOutputConstants, OutputSinkJsonKeys
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

CLOCK = VirtualClock()
RATE = 48000
K = MasterOutputConstants


class TestHardwareOutputStreamLongPush:
    """Hard skip with engine blocks of 2048 and 4096 samples."""

    @staticmethod
    def s_Run(push: int, stall: float, rate: int = RATE) -> dict[str, Any]:
        """Push `push`-sample blocks against 10 ms device reads for 6 s with a device stall at 3 s.

        Returns the final status dict; stall 0 runs without a stall.
        """
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
            assert svc.m_open(3, "Dev", rate, push).m_is_ok()
            period = rate // 100
            out = np.zeros((period, 2), dtype=np.float32)
            blk = np.full(push, 0.1, dtype=np.float32)
            t_push, t_cb = 0.0, 0.0
            while t_cb < 6.0:
                if t_push <= t_cb:
                    CLOCK.m_set(max(t_push, t_cb - period / rate))
                    svc.m_push_block(blk)
                    t_push += push / rate
                    continue
                if not 3.0 <= t_cb < 3.0 + stall:
                    CLOCK.m_set(t_cb)
                    svc.m_audio_callback(out, period, None, None)
                t_cb += period / rate
            return svc.m_get_status_dict()
        except Exception:
            raise
        finally:
            pass

    def test_long_push_stall_hard_skips_instead_of_overrun(self) -> None:
        """T-HOS-14: push 2048, a 250 ms device stall fires one hard skip, no overrun/underrun."""
        try:
            status = self.s_Run(2048, 0.25)
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 1, status
            assert status[OutputSinkJsonKeys.OVERRUNS] == 0, status
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, status
            assert float(status[OutputSinkJsonKeys.FILL_MS]) < 80.0, status
        except Exception:
            raise
        finally:
            pass

    def test_extreme_push_stall_hard_skips(self) -> None:
        """T-HOS-15: push 4096 (a quarter of the ring), a 150 ms stall fires one hard skip."""
        try:
            status = self.s_Run(4096, 0.15)
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 1, status
            assert status[OutputSinkJsonKeys.OVERRUNS] == 0, status
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, status
        except Exception:
            raise
        finally:
            pass

    def test_a_high_rate_leaves_room_for_the_hard_skip(self) -> None:
        """At 192 kHz the reserve alone is 7680 samples; the ring grows with it."""
        try:
            status = self.s_Run(4096, 0.15, 192000)
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 1, status
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, status
        except Exception:
            raise
        finally:
            pass

    def test_long_push_never_false_triggers(self) -> None:
        """T-HOS-16: without a stall, pushes of 2048 and 4096 never hard-skip or xrun."""
        try:
            for push in (2048, 4096):
                status = self.s_Run(push, 0.0)
                assert status[OutputSinkJsonKeys.HARD_SKIPS] == 0, (push, status)
                assert status[OutputSinkJsonKeys.OVERRUNS] == 0, (push, status)
                assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, (push, status)
        except Exception:
            raise
        finally:
            pass
