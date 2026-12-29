"""Unit tests for BrowserAudioStreamService consumer-side flushes and session handover."""

from unittest.mock import MagicMock

import numpy as np
import pytest

from src.audio import BrowserAudioStreamService
from src.dsp_math import SpscRingBuffer


class TestBrowserAudioStreamService:
    """Flushes never move the producer cursor; a superseded session cannot consume samples."""

    def test_new_session_drops_queued_samples_on_the_consumer_side(self) -> None:
        """Samples queued before a new session are skipped by the consumer; later ones play."""
        try:
            stream = BrowserAudioStreamService(chunk_frames=128)
            assert stream.m_push_monitor_block(np.full(256, 0.5, dtype=np.float32)) == 256
            session_id = stream.m_begin_session()
            assert stream.m_drop_stale_and_check_chunk(128) is False  # consumer applies the flush
            assert stream.m_push_monitor_block(np.full(128, 0.25, dtype=np.float32)) == 128
            assert stream.m_drop_stale_and_check_chunk(128) is True
            pcm = np.frombuffer(stream.m_read_pcm_chunk(128, session_id), dtype="<f4")
            assert np.allclose(pcm, 0.25)
            assert stream.m_drop_stale_and_check_chunk(128) is False
            assert stream.m_get_ring_metrics().m_get_overrun_count() == 0
        except Exception:
            raise
        finally:
            pass

    def test_flush_request_does_not_touch_the_producer_cursor(self) -> None:
        """m_flush_ring only raises a flag: queued samples stay until the consumer skips them."""
        try:
            stream = BrowserAudioStreamService(chunk_frames=128)
            block = np.full(128, 0.1, dtype=np.float32)
            for _ in range(4):
                stream.m_push_monitor_block(block)
            assert stream.m_flush_ring() is True
            assert stream.m_get_ring_metrics().m_get_unread_samples() == 512
            assert stream.m_drop_stale_and_check_chunk(128) is False
            assert stream.m_get_ring_metrics().m_get_unread_samples() == 0
            stream.m_push_monitor_block(block)
            assert stream.m_drop_stale_and_check_chunk(128) is True
            assert stream.m_drop_stale_and_check_chunk(256) is False
        except Exception:
            raise
        finally:
            pass

    def test_samples_written_after_the_flush_request_are_kept(self) -> None:
        """Only samples written before the request are skipped, even when the consumer is late."""
        try:
            stream = BrowserAudioStreamService(chunk_frames=128)
            stream.m_push_monitor_block(np.full(256, 0.5, dtype=np.float32))
            assert stream.m_flush_ring() is True
            stream.m_push_monitor_block(np.full(128, 0.7, dtype=np.float32))
            assert stream.m_drop_stale_and_check_chunk(128) is True
            assert stream.m_get_ring_metrics().m_get_unread_samples() == 128
            pcm = np.frombuffer(stream.m_read_pcm_chunk(128), dtype="<f4")
            assert np.allclose(pcm, 0.7)
        except Exception:
            raise
        finally:
            pass

    def test_superseded_session_reads_nothing(self) -> None:
        """After a newer session starts, the old session reads b'' and leaves samples queued."""
        try:
            stream = BrowserAudioStreamService(chunk_frames=128)
            old_id = stream.m_begin_session()
            new_id = stream.m_begin_session()
            assert stream.m_drop_stale_and_check_chunk(128) is False
            stream.m_push_monitor_block(np.full(128, 0.3, dtype=np.float32))
            assert stream.m_read_pcm_chunk(128, old_id) == b""
            pcm = np.frombuffer(stream.m_read_pcm_chunk(128, new_id), dtype="<f4")
            assert np.allclose(pcm, 0.3)
        except Exception:
            raise
        finally:
            pass

    def test_ring_counters_restart_at_each_applied_flush(self) -> None:
        """Overruns from an idle period before a session do not show in that session's metrics."""
        try:
            stream = BrowserAudioStreamService(ring_capacity=256, chunk_frames=128)
            for _ in range(4):
                stream.m_push_monitor_block(np.full(128, 0.2, dtype=np.float32))
            assert stream.m_get_ring_metrics().m_get_overrun_count() > 0
            stream.m_begin_session()
            assert stream.m_drop_stale_and_check_chunk(128) is False
            assert stream.m_get_ring_metrics().m_get_overrun_count() == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_block_that_fails_counts_as_an_overrun(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ARCH-R3-15: the push returns 0, and the next flush starts the count anew."""
        try:
            broken = MagicMock(side_effect=RuntimeError("broken"))
            monkeypatch.setattr(SpscRingBuffer, "m_write", broken)
            stream = BrowserAudioStreamService(chunk_frames=128)
            assert stream.m_push_monitor_block(np.zeros(128, dtype=np.float32)) == 0
            assert stream.m_get_ring_metrics().m_get_overrun_count() == 1
            assert stream.m_flush_ring() is True
            assert stream.m_drop_stale_and_check_chunk(128) is False
            assert stream.m_get_ring_metrics().m_get_overrun_count() == 0
        except Exception:
            raise
        finally:
            pass

    def test_browser_stream_session_invalidation(self) -> None:
        """A newer session or a reset ends the current one."""
        try:
            stream = BrowserAudioStreamService(chunk_frames=128)
            first_session = stream.m_begin_session()
            assert stream.m_is_session_current(first_session) is True
            second_session = stream.m_begin_session()
            assert stream.m_is_session_current(first_session) is False
            assert stream.m_is_session_current(second_session) is True

            stream.m_reset()
            assert stream.m_is_session_current(second_session) is False
        except Exception:
            raise
        finally:
            pass
