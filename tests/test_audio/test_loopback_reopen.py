"""The speaker capture for the echo canceller notices its own death and opens itself again."""

import ctypes
import time
from collections.abc import Callable, Generator
from pathlib import Path

import numpy as np
import pytest

from src.audio import (
    LoopbackCaptureState,
    LoopbackDeviceInfo,
    LoopbackJsonKeys,
    LoopbackPacket,
    LoopbackReadState,
    LoopbackReferenceService,
    LoopbackTarget,
    WasapiComVtableCaller,
    WasapiLoopbackConstants,
    WasapiMixFormat,
)
from src.audio.wasapi_loopback_stream.utils import Audio_Drain_Capture_Packets
from src.dsp_core import ServiceResult
from tests.support.engine_stack import EngineStack
from tests.support.scripted_loopback_factory import ScriptedLoopbackFactory as Speakers


class TestLoopbackReopen:
    """Lost, unstartable and replaced speakers never leave the echo canceller deaf for good."""

    BLOCK: int = 128
    PERIOD: int = 480
    PERIODS: int = 4  # more than the reader waits for before it starts
    DEADLINE_S: float = 20.0
    SHORT_S: float = 0.01
    E_DEVICE_INVALIDATED: int = -2004287484  # AUDCLNT_E_DEVICE_INVALIDATED, 0x88890004

    @pytest.fixture(autouse=True)
    def m_short_waits(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Shorten the waits between two attempts and between two default-speaker checks."""
        try:
            for name in ("REOPEN_WAIT_FIRST_S", "REOPEN_WAIT_MAX_S", "DEFAULT_CHECK_INTERVAL_S"):
                monkeypatch.setattr(WasapiLoopbackConstants, name, self.SHORT_S)
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture(params=[False, True], ids=["polled", "event_driven"])
    def m_speakers(self, request: pytest.FixtureRequest) -> Speakers:
        """Provide speakers under the test's control: polled ones, and as WASAPI wakes us."""
        try:
            return Speakers(is_event_driven=request.param)
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture
    def m_service(self, m_speakers: Speakers) -> Generator[LoopbackReferenceService, None, None]:
        """Provide a service on these speakers and stop it after the test."""
        service = LoopbackReferenceService(factory=m_speakers, block_size=self.BLOCK)
        try:
            yield service
        except Exception:
            raise
        finally:
            service.m_stop()

    @classmethod
    def c_WaitFor(cls, condition: Callable[[], bool]) -> bool:
        """Poll until the condition holds; False only after a very generous deadline."""
        try:
            deadline = time.monotonic() + cls.DEADLINE_S
            while not condition() and time.monotonic() < deadline:
                time.sleep(cls.SHORT_S)
            return condition()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CountCause(entries: list[str], cause: str) -> int:
        """Return how many log entries name this cause of a refused opening."""
        try:
            start = WasapiLoopbackConstants.MSG_OPEN_CAUSE.format(cause="")
            return sum(entry.startswith(start) and cause in entry for entry in entries)
        except Exception:
            raise
        finally:
            pass

    def test_speakers_that_cannot_be_listed_give_a_plain_sentence(
        self,
        m_service: LoopbackReferenceService,
        m_speakers: Speakers,
        monkeypatch: pytest.MonkeyPatch,
        logged_failures: list[str],
    ) -> None:
        """NEW-74: the code of Windows stands in the log, not on the page."""
        try:
            refusal: ServiceResult[list[LoopbackDeviceInfo]] = ServiceResult.s_Err("0x88890004")
            monkeypatch.setattr(m_speakers, "m_list_render_devices", lambda: refusal)
            listed = m_service.m_list_devices()
            assert listed.m_is_err() and listed.m_get_data() == []
            assert listed.m_get_message().startswith(WasapiLoopbackConstants.MSG_LIST_FAILED)
            assert "0x" not in listed.m_get_message()
            assert any("0x88890004" in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_State(service: LoopbackReferenceService) -> object:
        """Return the capture state that GET /api/state reports."""
        try:
            return service.m_get_status_dict()[LoopbackJsonKeys.STATE]
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_IsRunning(cls, service: LoopbackReferenceService) -> bool:
        """Return True when status and service agree that the capture runs."""
        try:
            running = LoopbackCaptureState.RUNNING.value
            return cls.c_State(service) == running and service.m_is_enabled()
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_CanHear(cls, service: LoopbackReferenceService, speakers: Speakers) -> bool:
        """Play some periods on the newest stream and return True when they reach the reader."""
        try:
            for _ in range(cls.PERIODS):
                tone = np.full(cls.PERIOD, 0.3, dtype=np.float32)
                speakers.m_streams[-1].m_deliver(
                    LoopbackPacket(tone, m_is_silent=False, m_arrival_s=time.perf_counter())
                )
            queued = cls.PERIODS * cls.PERIOD
            assert cls.c_WaitFor(lambda: service.m_get_ring().m_available_read() >= queued)
            heard = np.zeros(cls.BLOCK, dtype=np.float32)
            state = service.m_read_aligned_block(heard, cls.BLOCK)
            return state.m_has_signal() and bool(heard[-1] > 0.2)
        except Exception:
            raise
        finally:
            pass

    def test_dead_capture_is_reported_and_opened_again(
        self, m_service: LoopbackReferenceService, m_speakers: Speakers
    ) -> None:
        """An unplugged headset shows as lost, gives silence, and is heard again when it is back."""
        try:
            assert m_service.m_start_capture(Speakers.HEADSET).m_is_ok()
            assert self.c_CanHear(m_service, m_speakers)
            assert self.c_WaitFor(lambda: m_speakers.m_streams[0].m_awake_calls > 0)

            m_speakers.m_is_plugged_in = False
            m_speakers.m_streams[0].m_is_dead = True
            lost = LoopbackCaptureState.LOST.value
            assert self.c_WaitFor(lambda: self.c_State(m_service) == lost)
            assert m_service.m_is_enabled() is False
            block = np.ones(self.BLOCK, dtype=np.float32)
            assert m_service.m_read_aligned_block(block, self.BLOCK) is LoopbackReadState.OFF
            np.testing.assert_array_equal(block, 0.0)
            assert self.c_WaitFor(lambda: m_speakers.m_streams[0].m_is_closed)

            m_speakers.m_is_plugged_in = True
            assert self.c_WaitFor(lambda: self.c_IsRunning(m_service))
            assert len(m_speakers.m_streams) == 2
            assert self.c_CanHear(m_service, m_speakers)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("flaw", ["m_is_plugged_in", "m_can_start"])
    def test_failed_first_start_is_an_error_and_is_retried(
        self, m_service: LoopbackReferenceService, m_speakers: Speakers, flaw: str
    ) -> None:
        """A speaker that does not open or start is reported in plain words and tried again."""
        try:
            setattr(m_speakers, flaw, False)
            result = m_service.m_start_capture(Speakers.HEADSET)
            plain = WasapiLoopbackConstants.MSG_OPEN_FAILED
            assert result.m_is_err() and result.m_get_message() == plain
            assert m_service.m_get_status_dict()[LoopbackJsonKeys.REASON] == plain
            assert m_service.m_is_enabled() is False
            assert self.c_State(m_service) == LoopbackCaptureState.LOST.value

            setattr(m_speakers, flaw, True)
            assert self.c_WaitFor(lambda: self.c_IsRunning(m_service))
            assert self.c_CanHear(m_service, m_speakers)
            assert all(stream.m_is_closed for stream in m_speakers.m_streams[:-1])
        except Exception:
            raise
        finally:
            pass

    def test_a_speaker_rate_that_cannot_be_converted_is_refused(
        self,
        m_service: LoopbackReferenceService,
        m_speakers: Speakers,
        logged_failures: list[str],
    ) -> None:
        """384 kHz gives an error, with the rate in the log, not a reference at a wrong speed."""
        try:
            m_speakers.m_sample_rate = 384000
            result = m_service.m_start_capture(Speakers.HEADSET)
            assert result.m_is_err() and self.c_CountCause(logged_failures, "384000") == 1
            assert m_service.m_is_enabled() is False
            assert self.c_State(m_service) == LoopbackCaptureState.LOST.value

            m_speakers.m_sample_rate = 192000
            assert self.c_WaitFor(lambda: self.c_IsRunning(m_service))
        except Exception:
            raise
        finally:
            pass

    def test_a_capture_that_does_not_come_back_after_a_rate_change_is_an_error(
        self,
        m_service: LoopbackReferenceService,
        m_speakers: Speakers,
        logged_failures: list[str],
    ) -> None:
        """ARCH-AUDIO-03: the new engine rate opens the speaker again, which can fail."""
        try:
            assert m_service.m_start_capture(Speakers.HEADSET).m_is_ok()
            assert m_service.m_update_sample_rate(44100, self.BLOCK).m_is_ok()
            m_speakers.m_is_plugged_in = False
            refused = m_service.m_update_sample_rate(48000, self.BLOCK)
            assert refused.m_is_err() and self.c_CountCause(logged_failures, "unplugged") == 1
        except Exception:
            raise
        finally:
            pass

    def test_stop_ends_the_retries(
        self, m_service: LoopbackReferenceService, m_speakers: Speakers
    ) -> None:
        """After a stop a lost speaker stays closed, also when it comes back."""
        try:
            m_speakers.m_is_plugged_in = False
            assert m_service.m_start_capture(Speakers.HEADSET).m_is_err()
            thread = m_service.m_get_thread()
            assert thread is not None and thread.is_alive()
            assert m_service.m_stop()
            assert not thread.is_alive()
            assert m_speakers.m_streams == []
            assert self.c_State(m_service) == LoopbackCaptureState.OFF.value
        except Exception:
            raise
        finally:
            pass

    def test_default_follows_a_new_default_speaker(
        self, m_service: LoopbackReferenceService, m_speakers: Speakers
    ) -> None:
        """'default' moves with the Windows default speaker while the old one still plays."""
        try:
            assert m_service.m_start_capture("default").m_is_ok()
            assert m_service.m_get_active_device_name() == "Headset"
            m_speakers.m_default_id = Speakers.SPEAKERS
            assert self.c_WaitFor(lambda: len(m_speakers.m_streams) == 2)
            assert self.c_WaitFor(lambda: self.c_IsRunning(m_service))
            assert m_service.m_get_active_device_name() == "Desk Speakers"
            assert m_speakers.m_streams[0].m_is_closed
        except Exception:
            raise
        finally:
            pass

    def test_default_never_moves_to_a_virtual_cable(
        self, m_service: LoopbackReferenceService, m_speakers: Speakers
    ) -> None:
        """The cable carries the user's own voice: following it would cancel that voice."""
        try:
            assert m_service.m_start_capture("default").m_is_ok()
            m_speakers.m_default_id = Speakers.CABLE
            asked = m_speakers.m_default_asks  # the check of the default has to run a few times
            assert self.c_WaitFor(lambda: m_speakers.m_default_asks >= asked + 4)
            assert self.c_IsRunning(m_service)
            assert len(m_speakers.m_streams) == 1

            m_speakers.m_streams[0].m_is_dead = True
            lost = LoopbackCaptureState.LOST.value
            assert self.c_WaitFor(lambda: self.c_State(m_service) == lost)
            asked = m_speakers.m_default_asks  # and so does each new attempt to open
            assert self.c_WaitFor(lambda: m_speakers.m_default_asks >= asked + 4)
            assert len(m_speakers.m_streams) == 1
            m_speakers.m_default_id = Speakers.HEADSET
            assert self.c_WaitFor(lambda: self.c_IsRunning(m_service))
        except Exception:
            raise
        finally:
            pass

    def test_a_virtual_cable_that_is_the_default_at_the_start_is_refused(
        self, m_service: LoopbackReferenceService, m_speakers: Speakers
    ) -> None:
        """QUALITY-AUDIO-30: the status says why; a cable the user chose himself is captured."""
        try:
            m_speakers.m_default_id = Speakers.CABLE
            refused = m_service.m_start_capture("default")
            assert refused.m_is_err() and "virtual cable" in refused.m_get_message()
            assert self.c_State(m_service) == LoopbackCaptureState.LOST.value
            reason = m_service.m_get_status_dict()[LoopbackJsonKeys.REASON]
            assert reason == refused.m_get_message()
            asked = m_speakers.m_default_asks  # the retries have to run a few times
            assert self.c_WaitFor(lambda: m_speakers.m_default_asks >= asked + 4)
            assert m_speakers.m_streams == []

            m_speakers.m_default_id = Speakers.HEADSET
            assert self.c_WaitFor(lambda: self.c_IsRunning(m_service))
            assert m_service.m_get_status_dict()[LoopbackJsonKeys.REASON] == ""
            m_speakers.m_default_id = Speakers.CABLE
            assert m_service.m_start_capture(Speakers.CABLE).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_engine_keeps_the_wish_after_a_failed_start(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """A speaker that is missing now is still wanted at the next engine start."""
        try:
            engine = EngineStack(tmp_path).m_engine
            service = engine.m_get_loopback_service()
            speakers = Speakers()
            speakers.m_is_plugged_in = False
            monkeypatch.setattr(
                service, "_LoopbackReferenceService__m_factory", speakers
            )
            try:
                assert engine.m_start().m_is_ok()
                wish = LoopbackTarget(Speakers.HEADSET, True)
                assert engine.m_set_loopback_target(wish).m_is_err()
                assert engine.m_is_loopback_wanted() is True
                assert engine.m_stop().m_is_ok()
                speakers.m_is_plugged_in = True
                assert engine.m_start().m_is_ok()
                assert self.c_IsRunning(service)
            finally:
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_speaker_is_captured_only_while_the_engine_runs(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """QUALITY-AUDIO-14: a wish made while the engine is off opens nothing until it starts."""
        try:
            engine = EngineStack(tmp_path).m_engine
            service = engine.m_get_loopback_service()
            speakers = Speakers()
            monkeypatch.setattr(service, "_LoopbackReferenceService__m_factory", speakers)
            try:
                wish = LoopbackTarget(Speakers.HEADSET, True)
                assert engine.m_set_loopback_target(wish).m_is_ok()
                assert service.m_get_thread() is None and speakers.m_streams == []
                assert engine.m_start().m_is_ok()
                assert self.c_IsRunning(service)
                assert engine.m_stop().m_is_ok()
                assert service.m_start_capture(Speakers.HEADSET).m_is_ok()
                assert engine.m_stop().m_is_ok()
                assert service.m_get_thread() is None
            finally:
                service.m_stop()
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_switching_off_does_not_look_for_speakers(
        self,
        m_service: LoopbackReferenceService,
        m_speakers: Speakers,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """QUALITY-AUDIO-24: a scan activates every speaker, under the lock of the engine."""
        try:
            scans: list[int] = []
            find = m_speakers.m_list_render_devices
            assert m_service.m_start_capture(Speakers.HEADSET).m_is_ok()
            monkeypatch.setattr(
                m_speakers, "m_list_render_devices", lambda: scans.append(1) or find()
            )
            assert m_service.m_stop()
            assert m_service.m_stop()
            assert scans == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("hresult", "is_error"), [(0, False), (E_DEVICE_INVALIDATED, True)])
    def test_windows_read_error_is_not_an_empty_packet(
        self, monkeypatch: pytest.MonkeyPatch, hresult: int, is_error: bool
    ) -> None:
        """GetNextPacketSize: 'no packet yet' and 'device gone' are told apart."""
        try:
            monkeypatch.setattr(
                WasapiComVtableCaller, "s_CallHr", staticmethod(lambda *_args: hresult)
            )
            packet = Audio_Drain_Capture_Packets(
                ctypes.c_void_p(1), 1920, WasapiMixFormat(48000, 2, 32, 8, True)
            )
            assert packet.m_frame_count() == 0
            assert packet.m_is_error is is_error
        except Exception:
            raise
        finally:
            pass
