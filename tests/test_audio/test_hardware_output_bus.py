"""HardwareOutputBus: master and monitor sinks run independently and concurrently (21-002A)."""

import numpy as np

from src.audio import HardwareOutputBus, MasterOutputConstants, OutputSinkJsonKeys
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory

RATE = 48000
BLOCK = 128
# enough to start playing
START_BLOCKS = round(RATE * MasterOutputConstants.TARGET_FILL_MS / 1000.0) // BLOCK + 4


class TestHardwareOutputBus:
    """Master and monitor sinks are independent and run concurrently (D6)."""

    def test_push_feeds_only_active_sinks(self) -> None:
        """Only opened sinks receive blocks; status lists both sinks."""
        try:
            bus = HardwareOutputBus(MockAudioStreamFactory())
            bus.m_get_master().m_open(1, "CABLE Input", RATE, BLOCK)
            block = np.full(BLOCK, 0.1, dtype=np.float32)
            for _ in range(START_BLOCKS):
                assert bus.m_push(block, block)
            out = np.zeros((BLOCK, 2), dtype=np.float32)
            assert bus.m_get_master().m_audio_callback(out, BLOCK, None, None) is True
            assert bus.m_get_monitor().m_audio_callback(out, BLOCK, None, None) is False
            status = bus.m_get_status_dict()
            assert set(status) == {
                OutputSinkJsonKeys.MASTER,
                OutputSinkJsonKeys.MONITOR,
            }
            assert bus.m_close_all()
            assert not bus.m_get_master().m_is_active()
        except Exception:
            raise
        finally:
            pass
