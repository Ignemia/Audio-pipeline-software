"""KD-071: holes in the device's own buffer are counted, which PortAudio does not report."""

from pathlib import Path

import numpy as np

from src.audio import HardwareOutputStreamService, OutputSinkJsonKeys
from src.diagnostics import OutputSinkWatcher, RuntimeLog
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

RATE = 48000
BLOCK = 128
PERIOD = 480  # 10 ms, what Windows takes out of the buffer at once
BUFFER_MS = 22.0
BLOCKS_QUEUED = RATE // 10 // BLOCK


class TestOutputDeviceHoles:
    """A callback that comes later than the device buffer lasts means silence was played."""

    @staticmethod
    def c_Open(clock: VirtualClock, buffer_ms: float = BUFFER_MS) -> HardwareOutputStreamService:
        """Open a stand-in device with a buffer of buffer_ms and queue some sound."""
        try:
            factory = MockAudioStreamFactory()
            factory.m_output_latency_ms = buffer_ms
            sink = HardwareOutputStreamService(factory, clock=clock.m_now)
            assert sink.m_open(3, "Cable", RATE, BLOCK).m_is_ok()
            TestOutputDeviceHoles.c_Queue(sink)
            return sink
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Queue(sink: HardwareOutputStreamService) -> bool:
        """Queue 100 ms of sound, more than enough to start with."""
        try:
            block = np.full(BLOCK, 0.1, dtype=np.float32)
            for _ in range(BLOCKS_QUEUED):
                sink.m_push_block(block)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CallAfter(
        sink: HardwareOutputStreamService, clock: VirtualClock, gap_ms: float, fed: bool = True
    ) -> int:
        """Let the device call back gap_ms after its last call; return the holes counted so far."""
        try:
            if fed:
                sink.m_push_block(np.full(PERIOD, 0.1, dtype=np.float32))
            clock.m_set(clock.m_now() + gap_ms / 1000.0)
            sink.m_audio_callback(np.zeros((PERIOD, 2), dtype=np.float32), PERIOD, None, None)
            return sink.m_get_status().m_device_holes
        except Exception:
            raise
        finally:
            pass

    def test_only_a_gap_longer_than_the_buffer_is_a_hole(self) -> None:
        """On time and a little late is fine; each longer gap counts once, until it opens anew."""
        try:
            clock = VirtualClock()
            sink = self.c_Open(clock)
            assert [self.c_CallAfter(sink, clock, gap) for gap in (10, 10, 21, 10)] == [0] * 4
            assert [self.c_CallAfter(sink, clock, gap) for gap in (23, 10, 60)] == [1, 1, 2]
            assert sink.m_get_status_dict()[OutputSinkJsonKeys.DEVICE_HOLES] == 2
            assert sink.m_open(3, "Cable", RATE, BLOCK).m_is_ok()
            assert sink.m_get_status().m_device_holes == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_gap_in_silence_is_no_hole(self) -> None:
        """Before the first sound and after an empty queue nothing audible can break off."""
        try:
            clock = VirtualClock()
            sink = self.c_Open(clock)
            assert self.c_CallAfter(sink, clock, 500) == 0
            while sink.m_get_status().m_underruns == 0:
                assert self.c_CallAfter(sink, clock, 10, fed=False) == 0
            assert self.c_CallAfter(sink, clock, 500, fed=False) == 0
            self.c_Queue(sink)
            assert self.c_CallAfter(sink, clock, 500) == 0
            assert self.c_CallAfter(sink, clock, 500) == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_device_that_hides_its_buffer_counts_nothing(self) -> None:
        """Without a reported delay a late callback cannot be judged."""
        try:
            clock = VirtualClock()
            sink = self.c_Open(clock, buffer_ms=0.0)
            assert [self.c_CallAfter(sink, clock, gap) for gap in (10, 60)] == [0, 0]
        except Exception:
            raise
        finally:
            pass

    def test_new_holes_reach_the_log(self, tmp_path: Path) -> None:
        """The probe of the output sinks reports them like every other dropout."""
        clock = VirtualClock()
        try:
            RuntimeLog.s_Configure(True, tmp_path, flush_interval_s=300.0)
            sink = self.c_Open(clock)
            watcher = OutputSinkWatcher(lambda: {"master": sink.m_get_status()})
            assert self.c_CallAfter(sink, clock, 10) == 0
            assert watcher.m_poll() == 0
            assert self.c_CallAfter(sink, clock, 40) == 1
            assert watcher.m_poll() == 1
            RuntimeLog.s_Flush()
            text = "".join(log.read_text(encoding="utf-8") for log in tmp_path.glob("*.log"))
            assert "output master device_holes +1" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
