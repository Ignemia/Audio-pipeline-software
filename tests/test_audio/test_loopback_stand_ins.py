"""The speaker stream stand-ins refuse and report errors where the WASAPI stream does."""

from collections.abc import Callable

import pytest

from src.audio import ILoopbackStream
from tests.support.mock_loopback_stream import MockLoopbackStream
from tests.support.periodic_drift_mock_factory import PeriodicDriftMockFactory
from tests.support.periodic_drift_mock_stream import PeriodicDriftMockStream
from tests.support.scripted_loopback_stream import ScriptedLoopbackStream
from tests.support.tone_loopback_stream import ToneLoopbackStream


class TestLoopbackStandIns:
    """A service that reads a stream it stopped or closed must not pass with these."""

    @pytest.mark.parametrize(
        "make_stream",
        [MockLoopbackStream, PeriodicDriftMockStream, ScriptedLoopbackStream, ToneLoopbackStream],
    )
    def test_packets_come_only_while_the_stream_runs(
        self, make_stream: Callable[[], ILoopbackStream]
    ) -> None:
        """Before the start and after stop or close a read is an error; closed stays closed."""
        try:
            stream = make_stream()
            assert stream.m_read_packet(480).m_is_error
            assert stream.m_start() and not stream.m_start()
            assert not stream.m_read_packet(480).m_is_error
            assert stream.m_stop() and not stream.m_stop()
            assert stream.m_read_packet(480).m_is_error
            assert stream.m_start() and stream.m_close()
            assert stream.m_read_packet(480).m_is_error
            assert not stream.m_start()
        except Exception:
            raise
        finally:
            pass

    def test_the_periodic_factory_opens_a_new_stream_of_its_speaker_only(self) -> None:
        """An unknown endpoint is refused and a closed stream is not handed out again."""
        try:
            factory = PeriodicDriftMockFactory()
            first = factory.m_open_loopback(PeriodicDriftMockFactory.SPEAKERS).m_get_data()
            assert first is not None and first.m_close()
            second = factory.m_open_loopback(PeriodicDriftMockFactory.SPEAKERS).m_get_data()
            assert second is not None and second is not first and second.m_start()
            assert factory.m_stream is second
            assert factory.m_open_loopback("{somewhere-else}").m_is_err()
        except Exception:
            raise
        finally:
            pass
