"""The delay PortAudio reports for a real stream reaches the app in milliseconds."""

from types import SimpleNamespace

import pytest

from src.audio import SoundDeviceManagedStream
from tests.support.closing_race_stream import ClosingRaceStream


class TestSoundDeviceManagedStream:
    """PortAudio reports seconds and frees the stream while it closes it."""

    @pytest.mark.parametrize(
        ("stream", "expected_ms"),
        [
            (SimpleNamespace(latency=0.012), 12.0),
            (SimpleNamespace(latency=-0.5), 0.0),
            (SimpleNamespace(latency=float("inf")), 0.0),
            (SimpleNamespace(latency=float("-inf")), 0.0),
            (SimpleNamespace(latency=float("nan")), 0.0),
            (SimpleNamespace(), 0.0),
        ],
    )
    def test_latency_is_given_in_milliseconds(self, stream: object, expected_ms: float) -> None:
        """A missing or negative value counts as no delay."""
        try:
            assert SoundDeviceManagedStream(stream).m_get_latency_ms() == pytest.approx(expected_ms)
        except Exception:
            raise
        finally:
            pass

    def test_state_query_never_reads_a_stream_that_is_being_closed(self) -> None:
        """A query during the close waits for its end and then reads "not running"."""
        try:
            raw = ClosingRaceStream()
            stream = SoundDeviceManagedStream(raw)
            raw.m_query = stream.m_is_active
            assert stream.m_is_active()
            assert stream.m_close()
            assert raw.m_thread is not None
            raw.m_thread.join()
            assert raw.m_freed_reads == 0
            assert raw.m_answers == [False]
        except Exception:
            raise
        finally:
            pass
