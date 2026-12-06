"""Background thread feeding alternating whisper/shout sine blocks to M11GateApiHarness."""

import threading
import time

import numpy as np

from tests.support.live_update_test_constants import LiveUpdateTestConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness


class LiveAudioFeeder:
    """Feeds alternating whisper and shout blocks into the mock stream from a helper thread."""

    def __init__(self, harness: M11GateApiHarness) -> None:
        """Create daemon feeder thread targeting ``harness.m_stream_factory``."""
        try:
            self.__m_harness: M11GateApiHarness = harness
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread = threading.Thread(target=self.__m_run, daemon=True)
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Start feeder thread and wait warmup duration."""
        try:
            self.__m_thread.start()
            time.sleep(LiveUpdateTestConstants.WARMUP_S)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Signal stop and join feeder thread cleanly."""
        try:
            self.__m_stop.set()
            self.__m_thread.join(timeout=LiveUpdateTestConstants.JOIN_S)
            return not self.__m_thread.is_alive()
        except Exception:
            raise
        finally:
            pass

    def __m_run(self) -> bool:
        """Inject alternating low/high amplitude blocks into active mock input stream."""
        try:
            stream = self.__m_harness.m_stream_factory.m_last_stream
            assert stream is not None
            idx = 0
            while not self.__m_stop.is_set():
                phrase = (idx // LiveUpdateTestConstants.PHRASE_BLOCKS) % 2
                amp = (
                    LiveUpdateTestConstants.WHISPER_AMP
                    if phrase == 0
                    else LiveUpdateTestConstants.SHOUT_AMP
                )
                t = (
                    np.arange(LiveUpdateTestConstants.BLOCK) + idx * LiveUpdateTestConstants.BLOCK
                ) / LiveUpdateTestConstants.SAMPLE_RATE
                block = amp * np.sin(2 * np.pi * LiveUpdateTestConstants.TONE_HZ * t)
                stream.m_inject_samples(block.astype(np.float32).reshape(-1, 1))
                idx += 1
                time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
            return True
        except Exception:
            raise
        finally:
            pass
