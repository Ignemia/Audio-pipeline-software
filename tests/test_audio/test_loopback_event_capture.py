"""The speaker capture as WASAPI drives it: an event wakes it, the packets carry a clock."""

from collections.abc import Iterator

import numpy as np
import pytest

from src.audio import (
    LoopbackPacket,
    LoopbackReferenceService,
    LoopbackSyncConstants,
    WasapiLoopbackConstants,
)
from src.dsp_math import PacketTimingDll
from tests.support.periodic_drift_mock_factory import PeriodicDriftMockFactory
from tests.support.scripted_loopback_factory import ScriptedLoopbackFactory

RATE = 48000
PERIOD = 480
PERIOD_S = 0.01
BLOCK = 128
FIRST_ARRIVAL_S = 100.0
QPC_START_S = 90_000.0  # the hardware clock counts from the start of the PC
WAIT_S = 20.0
LONG_WAIT_MS = 20_000
CLOSE_S = 1e-6


class TestLoopbackEventCapture:
    """TESTS-AUDIO-04: hardware time stamps, and the wait for the next packet."""

    @pytest.fixture(name="speaker")
    def m_speaker(self) -> Iterator[PeriodicDriftMockFactory]:
        """Return an event-driven speaker."""
        try:
            yield PeriodicDriftMockFactory(sample_rate=RATE, period_frames=PERIOD)
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture(name="service")
    def m_service(self, speaker: PeriodicDriftMockFactory) -> Iterator[LoopbackReferenceService]:
        """Return a running capture of that speaker, stopped after the test."""
        service = LoopbackReferenceService(factory=speaker, sample_rate=RATE, block_size=BLOCK)
        try:
            assert service.m_start_capture("{mock-periodic}").m_is_ok()
            yield service
        except Exception:
            raise
        finally:
            service.m_stop()

    @pytest.fixture(name="used_times")
    def m_used_times(self, monkeypatch: pytest.MonkeyPatch) -> list[float]:
        """Return the packet times that reach the clock matching, in order."""
        times: list[float] = []
        real_update = PacketTimingDll.m_update

        def record(
            loop: PacketTimingDll,
            timestamp_s: float,
            packet_frames: int,
            discontinuity: bool = False,
            packets: int = 1,
        ) -> float:
            """Note the time, then update the timing loop."""
            times.append(timestamp_s)
            return real_update(loop, timestamp_s, packet_frames, discontinuity, packets=packets)

        try:
            monkeypatch.setattr(PacketTimingDll, "m_update", record)
            return times
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Play(
        service: LoopbackReferenceService,
        speaker: PeriodicDriftMockFactory,
        arrival_s: float,
        hardware_s: float,
    ) -> bool:
        """Deliver one packet through the capture thread and let the DSP worker read a block."""
        try:
            speaker.m_stream.m_push_packet(
                np.full(PERIOD, 0.3, dtype=np.float32), arrival_s, hardware_s=hardware_s
            )
            assert speaker.m_stream.m_wait_consumed()
            service.m_read_aligned_block(np.zeros(BLOCK, dtype=np.float32), BLOCK, now_s=arrival_s)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_late_thread_does_not_move_the_capture_times(
        self,
        service: LoopbackReferenceService,
        speaker: PeriodicDriftMockFactory,
        used_times: list[float],
    ) -> None:
        """The first packet ties the hardware clock to ours; then only the hardware counts."""
        try:
            for index, late_s in enumerate((0.0, 0.008, 0.002, 0.045, 0.0)):
                self.c_Play(
                    service,
                    speaker,
                    arrival_s=FIRST_ARRIVAL_S + index * PERIOD_S + late_s,
                    hardware_s=QPC_START_S + index * PERIOD_S,
                )
            expected = [FIRST_ARRIVAL_S + index * PERIOD_S for index in range(5)]
            np.testing.assert_allclose(used_times, expected, rtol=0.0, atol=CLOSE_S)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("direction", [1.0, -1.0], ids=["forward", "back"])
    def test_a_jump_of_the_hardware_clock_ties_it_to_ours_again(
        self,
        service: LoopbackReferenceService,
        speaker: PeriodicDriftMockFactory,
        used_times: list[float],
        direction: float,
    ) -> None:
        """A small step is followed; a step beyond the limit, as after standby, is taken out."""
        try:
            limit_s = LoopbackSyncConstants.QPC_REANCHOR_DRIFT_S
            small_s = direction * (limit_s - 0.005)
            large_s = direction * (limit_s + 0.005)
            for index, step_s in enumerate((0.0, small_s, large_s, large_s)):
                self.c_Play(
                    service,
                    speaker,
                    arrival_s=FIRST_ARRIVAL_S + index * PERIOD_S,
                    hardware_s=QPC_START_S + index * PERIOD_S + step_s,
                )
            offsets = [
                used_s - FIRST_ARRIVAL_S - index * PERIOD_S
                for index, used_s in enumerate(used_times)
            ]
            np.testing.assert_allclose(offsets, [0.0, small_s, 0.0, 0.0], rtol=0.0, atol=CLOSE_S)
        except Exception:
            raise
        finally:
            pass

    def test_a_packet_without_a_hardware_time_is_stamped_on_arrival(
        self,
        service: LoopbackReferenceService,
        speaker: PeriodicDriftMockFactory,
        used_times: list[float],
    ) -> None:
        """Windows marks a time as invalid now and then; the next good one is still tied."""
        try:
            arrival_s = FIRST_ARRIVAL_S + PERIOD_S + 0.004
            self.c_Play(service, speaker, FIRST_ARRIVAL_S, QPC_START_S)
            self.c_Play(service, speaker, arrival_s, 0.0)
            self.c_Play(
                service, speaker, FIRST_ARRIVAL_S + 2 * PERIOD_S + 0.006, QPC_START_S + 2 * PERIOD_S
            )
            np.testing.assert_allclose(
                used_times,
                [FIRST_ARRIVAL_S, arrival_s, FIRST_ARRIVAL_S + 2 * PERIOD_S],
                rtol=0.0,
                atol=CLOSE_S,
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_stop_during_the_wait_ends_the_capture(self) -> None:
        """Nothing plays, so the thread waits for Windows; the stop still closes the speaker."""
        speakers = ScriptedLoopbackFactory(is_event_driven=True)
        service = LoopbackReferenceService(factory=speakers, sample_rate=RATE, block_size=BLOCK)
        try:
            assert service.m_start_capture(ScriptedLoopbackFactory.HEADSET).m_is_ok()
            stream, thread = speakers.m_streams[0], service.m_get_thread()
            assert thread is not None
            assert stream.m_is_waiting.wait(WAIT_S)
            assert service.m_get_diagnostics().m_event_driven
            assert service.m_stop()
            assert not thread.is_alive()
            assert stream.m_is_closed
            assert stream.m_read_count <= stream.m_wait_count  # it never read without a wait
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_a_packet_that_comes_after_the_stop_is_dropped(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A thread that outlives the stop must not play old sound into the next capture."""
        speakers = ScriptedLoopbackFactory(is_event_driven=True)
        service = LoopbackReferenceService(factory=speakers, sample_rate=RATE, block_size=BLOCK)
        try:
            monkeypatch.setattr(WasapiLoopbackConstants, "EVENT_WAIT_TIMEOUT_MS", LONG_WAIT_MS)
            monkeypatch.setattr(WasapiLoopbackConstants, "STOP_JOIN_TIMEOUT_S", 0.0)
            assert service.m_start_capture(ScriptedLoopbackFactory.HEADSET).m_is_ok()
            stream, thread = speakers.m_streams[0], service.m_get_thread()
            assert thread is not None
            assert stream.m_is_waiting.wait(WAIT_S)
            assert service.m_stop()
            assert thread.is_alive()

            stream.m_deliver(LoopbackPacket(np.full(PERIOD, 0.3, dtype=np.float32)))
            thread.join(WAIT_S)
            assert not thread.is_alive()
            assert service.m_get_ring().m_available_read() == 0
            assert stream.m_is_closed
        except Exception:
            raise
        finally:
            service.m_stop()
