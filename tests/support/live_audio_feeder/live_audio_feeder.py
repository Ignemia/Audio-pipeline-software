"""Background thread feeding alternating whisper/shout sine blocks to ApiHarness."""

import threading
import time

import numpy as np

from src.audio import AudioEngineConstants
from src.dsp_core import ILatencyReportingNode
from tests.support.api_harness import ApiHarness
from tests.support.live_update_test_constants import LiveUpdateTestConstants


class LiveAudioFeeder:
    """Feeds alternating whisper and shout blocks into the mock stream from a helper thread.

    A block is held back while the input ring is full, so no block is lost on a computer that is
    too slow for the interval. The longest such wait shows whether the audio thread was held up.
    """

    def __init__(
        self,
        harness: ApiHarness,
        interval_s: float = LiveUpdateTestConstants.FEED_SLEEP_S,
    ) -> None:
        """Create daemon feeder thread targeting ``harness.m_stream_factory``.

        interval_s is the pause between two blocks.
        """
        try:
            self.__m_harness: ApiHarness = harness
            self.__m_interval_s: float = interval_s
            self.__m_sent: int = 0
            self.__m_longest_wait_s: float = 0.0
            self.__m_processed_at_start: int = 0
            self.__m_failure: Exception | None = None
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread = threading.Thread(target=self.__m_run, daemon=True)
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Start the feeder thread and return once the engine has processed a first block."""
        try:
            engine = self.__m_harness.m_engine
            self.__m_processed_at_start = engine.m_get_blocks_processed()
            self.__m_thread.start()
            deadline = time.monotonic() + LiveUpdateTestConstants.BLOCK_WAIT_S
            while engine.m_get_blocks_processed() <= self.__m_processed_at_start:
                self.__m_wait_on(deadline)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop and join the feeder thread; raises when it hangs or ended with an error."""
        try:
            self.__m_stop.set()
            if self.__m_thread.ident is not None:
                self.__m_thread.join(timeout=LiveUpdateTestConstants.JOIN_S)
            if self.__m_failure is not None:
                raise RuntimeError("the feeder thread failed") from self.__m_failure
            assert not self.__m_thread.is_alive(), "the feeder thread hangs"
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_blocks_sent(self) -> int:
        """Return how many blocks went into the input stream."""
        try:
            return self.__m_sent
        except Exception:
            raise
        finally:
            pass

    def m_get_longest_wait_s(self) -> float:
        """Return the longest time in seconds that a block waited for room in the input ring."""
        try:
            return self.__m_longest_wait_s
        except Exception:
            raise
        finally:
            pass

    def m_wait_until_processed(self) -> int:
        """Wait for the engine to catch up; return the blocks it processed since the start."""
        try:
            engine = self.__m_harness.m_engine
            deadline = time.monotonic() + LiveUpdateTestConstants.BLOCK_WAIT_S
            target = self.__m_processed_at_start + self.__m_sent
            while engine.m_get_blocks_processed() < target and time.monotonic() < deadline:
                time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
            return engine.m_get_blocks_processed() - self.__m_processed_at_start
        except Exception:
            raise
        finally:
            pass

    def m_wait_until_metered(self) -> int:
        """Wait for a telemetry packet with sound at every node; return the blocks that needs.

        The first blocks give the last nodes only the silence that fills the delays, and most
        blocks publish no packet.
        """
        try:
            delay = sum(
                node.m_get_latency_samples()
                for node in self.__m_harness.m_graph.m_get_all_nodes()
                if isinstance(node, ILatencyReportingNode)
            )
            needed = delay // LiveUpdateTestConstants.BLOCK + 2  # the last one is all sound
            engine, telemetry = self.__m_harness.m_engine, self.__m_harness.m_telemetry
            deadline = time.monotonic() + LiveUpdateTestConstants.BLOCK_WAIT_S
            while engine.m_get_blocks_processed() - self.__m_processed_at_start < needed:
                self.__m_wait_on(deadline)
            packet = telemetry.m_get_latest().m_get_data()
            while telemetry.m_get_latest().m_get_data() is packet:
                self.__m_wait_on(deadline)
            return needed
        except Exception:
            raise
        finally:
            pass

    def __m_wait_on(self, deadline: float) -> bool:
        """Sleep for a moment; fail when the feeder ended or nothing came in time."""
        try:
            assert self.__m_thread.is_alive(), f"the feeder thread failed: {self.__m_failure}"
            assert time.monotonic() < deadline, "the engine processed no block"
            time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_wait_for_room(self) -> bool:
        """Wait until the input ring takes a whole block; False when the feeder is stopped."""
        started = time.monotonic()
        try:
            while not self.__m_stop.is_set():
                metrics = self.__m_harness.m_engine.m_get_ring_metrics()
                ring = metrics[AudioEngineConstants.KEY_INPUT_RING]
                room = ring.m_get_capacity() - ring.m_get_unread_samples()
                if room >= LiveUpdateTestConstants.BLOCK:
                    return True
                time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
            return False
        except Exception:
            raise
        finally:
            waited = time.monotonic() - started
            self.__m_longest_wait_s = max(self.__m_longest_wait_s, waited)

    def __m_run(self) -> bool:
        """Inject low and high blocks into the newest input stream, also after a restart."""
        try:
            idx = 0
            while self.__m_wait_for_room():
                stream = self.__m_harness.m_stream_factory.m_last_stream
                assert stream is not None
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
                self.__m_sent = idx
                time.sleep(self.__m_interval_s)
            return True
        except Exception as exc:
            self.__m_failure = exc  # m_stop raises it in the test's own thread
            return False
        finally:
            pass
