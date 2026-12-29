"""KD-070: the queue of an output holds enough for a block that comes late."""

import numpy as np
import pytest

from src.audio import HardwareOutputStreamService, MasterOutputConstants, OutputSinkStatus
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

RATE = 48000
PERIOD = 480
PHASES = 12  # how the device periods lie against the blocks is chance on a real computer
BLOCKS = 100
LATE_BLOCK = 90


class TestOutputReserve:
    """Blocks arrive on time except one; the device takes 10 ms at a time."""

    @staticmethod
    def c_Run(block_size: int, late_ms: float, phase: float) -> OutputSinkStatus:
        """Return the state of the sink after one block came late_ms too late."""
        try:
            clock = VirtualClock()
            factory = MockAudioStreamFactory()
            factory.m_output_latency_ms = 22.0
            sink = HardwareOutputStreamService(factory, clock=clock.m_now)
            assert sink.m_open(3, "Cable", RATE, block_size).m_is_ok()
            due = np.arange(BLOCKS) * block_size / RATE
            arrivals = due.copy()  # the blocks behind the late one wait for it
            arrivals[LATE_BLOCK:] = np.maximum(due[LATE_BLOCK:], due[LATE_BLOCK] + late_ms / 1000.0)
            block = np.full(block_size, 0.1, dtype=np.float32)
            out = np.zeros((PERIOD, 2), dtype=np.float32)
            pushed = 0
            for call in range(int(arrivals[-1] * RATE / PERIOD)):
                now = (call + phase) * PERIOD / RATE
                while arrivals[pushed] <= now:
                    clock.m_set(float(arrivals[pushed]))
                    sink.m_push_block(block)
                    pushed += 1
                clock.m_set(now)
                sink.m_audio_callback(out, PERIOD, None, None)
            return sink.m_get_status()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block_size", [256, 512, 1024])
    def test_a_block_may_come_30_ms_late(self, block_size: int) -> None:
        """Until 2026-12-29 every second block that was 20 ms late emptied the queue."""
        try:
            for step in range(PHASES):
                status = self.c_Run(block_size, 30.0, step / PHASES)
                assert (status.m_underruns, status.m_overruns) == (0, 0), (step, status)
        except Exception:
            raise
        finally:
            pass

    def test_the_reserve_is_part_of_the_shown_delay(self) -> None:
        """The waiting sound and the device's own buffer are what the output adds to the voice."""
        try:
            status = self.c_Run(256, 0.0, 0.5)
            reserve_ms = MasterOutputConstants.TARGET_FILL_MS
            assert status.m_get_delay_ms() == pytest.approx(reserve_ms + 22.0, abs=3.0)
        except Exception:
            raise
        finally:
            pass
