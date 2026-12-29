"""KD-071: the buffer asked of Windows outlasts a late callback, and every hole is counted."""

import numpy as np
import pytest

from src.audio import HardwareOutputStreamService, MasterOutputConstants, OutputSinkStatus
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

RATE = 48000
BLOCK = 1024
PERIOD = 480  # Windows takes 10 ms out of the buffer every 10 ms, sound or not
TICKS_PER_S = 1000
POLL_MS = 5  # how often PortAudio looks for free room in the buffer
LATE_FROM_MS = 1000
OLD_BUFFER_MS = 20.0
NEW_BUFFER_MS = MasterOutputConstants.WASAPI_LATENCY_S * 1000.0


class TestOutputDeviceBuffer:
    """A stand-in for the shared mode of Windows, in steps of 1 ms, around the real sink."""

    @staticmethod
    def c_Run(buffer_ms: float, late_ms: int, phase_ms: int) -> tuple[int, OutputSinkStatus]:
        """Hold back the callbacks once for late_ms; return the holes heard and the sink's state."""
        try:
            clock = VirtualClock()
            factory = MockAudioStreamFactory()
            factory.m_output_latency_ms = buffer_ms
            sink = HardwareOutputStreamService(factory, clock=clock.m_now)
            assert sink.m_open(3, "Cable", RATE, BLOCK).m_is_ok()
            block = np.full(BLOCK, 0.1, dtype=np.float32)
            room = round(RATE * buffer_ms / 1000.0)
            waiting, pushed, holes = 0, 0, 0
            for now_ms in range(2 * LATE_FROM_MS):
                clock.m_set(now_ms / TICKS_PER_S)
                while pushed * BLOCK * TICKS_PER_S <= now_ms * RATE:
                    sink.m_push_block(block)
                    pushed += 1
                if now_ms % 10 == phase_ms:
                    holes += int(waiting < PERIOD and now_ms > POLL_MS)
                    waiting = max(0, waiting - PERIOD)
                is_held_back = LATE_FROM_MS < now_ms < LATE_FROM_MS + late_ms
                if now_ms % POLL_MS == 0 and not is_held_back and waiting < room:
                    out = np.zeros((room - waiting, 2), dtype=np.float32)
                    sink.m_audio_callback(out, room - waiting, None, None)
                    waiting = room
            return holes, sink.m_get_status()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("late_ms", [20, 30, 40])
    def test_the_new_buffer_outlasts_a_late_callback(self, late_ms: int) -> None:
        """40 ms without a callback leave no hole, and the queue behind the buffer lasts as well."""
        try:
            for phase_ms in range(10):
                holes, status = self.c_Run(NEW_BUFFER_MS, late_ms, phase_ms)
                counts = (holes, status.m_device_holes, status.m_underruns, status.m_hard_skips)
                assert counts == (0, 0, 0, 0), phase_ms
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("buffer_ms", [OLD_BUFFER_MS, NEW_BUFFER_MS])
    def test_every_hole_is_counted(self, buffer_ms: float) -> None:
        """A callback later than the buffer lasts leaves a hole, and the sink shows it."""
        try:
            late_ms = round(buffer_ms) + 15
            for phase_ms in range(10):
                holes, status = self.c_Run(buffer_ms, late_ms, phase_ms)
                assert holes > 0, phase_ms
                assert status.m_device_holes == 1, phase_ms
        except Exception:
            raise
        finally:
            pass

    def test_the_longer_buffer_costs_at_most_30_ms(self) -> None:
        """The approved limit, and the shown delay contains the whole buffer."""
        try:
            assert OLD_BUFFER_MS < NEW_BUFFER_MS <= OLD_BUFFER_MS + 30.0
            _, status = self.c_Run(NEW_BUFFER_MS, 0, 0)
            expected = MasterOutputConstants.TARGET_FILL_MS + NEW_BUFFER_MS
            assert status.m_get_delay_ms() == pytest.approx(expected, abs=5.0)
        except Exception:
            raise
        finally:
            pass
