"""TESTS-R3-04: the speaker capture and its silence run from start to stop, on scripted calls."""

import ctypes
from contextlib import nullcontext
from types import SimpleNamespace

import numpy as np
import pytest

from src.audio import (
    WasapiComVtableCaller,
    WasapiLoopbackStream,
    WasapiSilentRenderKeeper,
    WaveFormatExStruct,
)
from src.audio import WasapiLoopbackConstants as Wasapi
from src.audio.wasapi_loopback_stream import utils as stream_utils
from src.audio.wasapi_loopback_stream import wasapi_loopback_stream as stream_mod
from src.audio.wasapi_silent_render_keeper import wasapi_silent_render_keeper as keeper_mod
from src.dsp_core import ServiceResult
from src.win32 import NamedEvent
from tests.support.scripted_com_calls import ScriptedComCalls

ENUMERATOR = 0x100
DEVICE = 0x30
CLIENT = 0x20
CAPTURE = 0x10
SILENCE_CLIENT = 0x50
RENDER = 0x40
BUFFER_FRAMES = 1920
SILENT_FLAG = 0x2  # AUDCLNT_BUFFERFLAGS_SILENT of audioclient.h
MIX_FORMAT = WaveFormatExStruct(
    wFormatTag=Wasapi.WAVE_FORMAT_IEEE_FLOAT,
    nChannels=2,
    nSamplesPerSec=48000,
    nBlockAlign=8,
    wBitsPerSample=32,
)
REFUSED = ScriptedComCalls.s_Set({}, hresult=-1)


class TestWasapiSpeakerCapture:
    """No audio device and no COM object is touched."""

    @staticmethod
    def c_Script(monkeypatch: pytest.MonkeyPatch, *clients: int) -> ScriptedComCalls:
        """A stereo float speaker at 48 kHz that hands out these clients in order."""
        try:
            com = ScriptedComCalls(monkeypatch)
            for module in (stream_mod, keeper_mod):
                monkeypatch.setattr(module.sys, "platform", "win32")
                monkeypatch.setattr(module, "WindowsComApartmentScope", nullcontext)
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                lambda: ServiceResult.s_Ok(ctypes.c_void_p(ENUMERATOR)),
            )
            com.m_on(ENUMERATOR, Wasapi.SLOT_GET_DEVICE, ScriptedComCalls.s_Set({1: DEVICE}))
            com.m_on(
                DEVICE,
                Wasapi.SLOT_DEV_ACTIVATE,
                *[ScriptedComCalls.s_Set({3: client}) for client in clients],
            )
            for client, service in ((CLIENT, CAPTURE), (SILENCE_CLIENT, RENDER)):
                com.m_on(
                    client,
                    Wasapi.SLOT_AC_GET_MIX_FORMAT,
                    ScriptedComCalls.s_Set({0: ctypes.addressof(MIX_FORMAT)}),
                )
                com.m_on(
                    client, Wasapi.SLOT_AC_GET_SERVICE, ScriptedComCalls.s_Set({1: service})
                )
            com.m_on(
                SILENCE_CLIENT,
                Wasapi.SLOT_AC_GET_BUFFER_SIZE,
                ScriptedComCalls.s_Set({0: BUFFER_FRAMES}),
            )
            return com
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("has_silence", [True, False])
    def test_a_capture_starts_reads_a_packet_stops_and_gives_everything_back(
        self, monkeypatch: pytest.MonkeyPatch, has_silence: bool
    ) -> None:
        """The capture runs with the silence beside it, and also when Windows refuses that."""
        try:
            com = self.c_Script(monkeypatch, CLIENT, SILENCE_CLIENT)
            if not has_silence:
                com.m_on(SILENCE_CLIENT, Wasapi.SLOT_AC_START, REFUSED)
            waits: list[int] = []
            closed: list[bool] = []
            signals = iter([NamedEvent.WAIT_SIGNALLED, NamedEvent.WAIT_FAILED])
            event = SimpleNamespace(
                m_is_open=lambda: True,
                m_get_handle=lambda: 99,
                m_wait=lambda timeout_ms: waits.append(timeout_ms) or next(signals),
                m_close=lambda: closed.append(True),
            )
            monkeypatch.setattr(stream_utils, "NamedEvent", lambda **_: event)
            sound = np.array([0.5, 0.5, 0.25, -0.25], np.float32)
            com.m_on(
                CAPTURE,
                Wasapi.SLOT_ACC_GET_NEXT_PACKET,
                ScriptedComCalls.s_Set({0: 2}),
                ScriptedComCalls.s_Set({0: 0}),
            )
            com.m_on(
                CAPTURE,
                Wasapi.SLOT_ACC_GET_BUFFER,
                ScriptedComCalls.s_Set({0: sound.ctypes.data, 1: 2}),
            )
            stream = WasapiLoopbackStream("speaker")
            assert stream.m_open().m_is_ok()
            assert stream.m_read_packet(480).m_is_error  # not started yet
            assert stream.m_start()
            assert not stream.m_start()  # it runs already
            assert stream.m_is_silent_keeper_active() is has_silence
            assert stream.m_keep_speakers_awake() is has_silence
            assert stream.m_wait_for_packet(20) and not stream.m_wait_for_packet(0)
            assert waits == [20, 1]
            packet = stream.m_read_packet(480)
            assert not packet.m_is_error and not packet.m_is_silent
            np.testing.assert_array_equal(packet.m_samples, [0.5, 0.0])
            assert stream.m_stop()
            assert not stream.m_is_silent_keeper_active()
            assert not stream.m_keep_speakers_awake()
            assert stream.m_read_packet(480).m_is_error
            assert stream.m_close()
            for client in (CLIENT, SILENCE_CLIENT):
                assert com.m_calls.count((client, Wasapi.SLOT_AC_START)) == 1
                assert com.m_calls.count((client, Wasapi.SLOT_AC_STOP)) == 1
            assert closed == [True]
            opened = [ENUMERATOR, DEVICE] * 2 + [CLIENT, CAPTURE, SILENCE_CLIENT, RENDER]
            assert sorted(com.m_released) == sorted(opened)
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_capture_plays_no_silence(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Nothing is read, the speaker gets no second client, and all is given back."""
        try:
            com = self.c_Script(monkeypatch, CLIENT)
            monkeypatch.setattr(
                stream_utils, "NamedEvent", lambda **_: SimpleNamespace(m_is_open=lambda: False)
            )
            com.m_on(CLIENT, Wasapi.SLOT_AC_START, REFUSED)
            stream = WasapiLoopbackStream("speaker")
            assert stream.m_open().m_is_ok()
            assert not stream.m_is_event_driven() and not stream.m_wait_for_packet(20)
            assert not stream.m_start()
            assert not stream.m_is_silent_keeper_active()
            assert stream.m_read_packet(480).m_is_error
            stream.m_close()
            assert (CLIENT, Wasapi.SLOT_AC_STOP) not in com.m_calls
            # the client without an event is replaced by a second one, so it goes back twice
            assert sorted(com.m_released) == sorted([ENUMERATOR, DEVICE, CLIENT, CLIENT, CAPTURE])
        except Exception:
            raise
        finally:
            pass

    def test_the_silence_fills_exactly_the_free_part(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every fill is flagged as silent; a full or refused buffer is left alone."""
        try:
            com = self.c_Script(monkeypatch, SILENCE_CLIENT)
            asked: list[int] = []
            written: list[tuple[int, int]] = []  # frames, flags
            com.m_on(
                SILENCE_CLIENT,
                Wasapi.SLOT_AC_GET_CURRENT_PADDING,
                *[ScriptedComCalls.s_Set({0: held}) for held in (0, 1440, BUFFER_FRAMES, 960)],
                REFUSED,
            )
            com.m_on(
                RENDER,
                Wasapi.SLOT_ARC_GET_BUFFER,
                lambda arguments: asked.append(arguments[0]) or 0,
                lambda arguments: asked.append(arguments[0]) or 0,
                REFUSED,
            )
            com.m_on(
                RENDER,
                Wasapi.SLOT_ARC_RELEASE_BUFFER,
                lambda arguments: written.append((arguments[0], arguments[1])) or 0,
            )
            keeper = WasapiSilentRenderKeeper("speaker")
            assert keeper.m_start().m_is_ok() and keeper.m_is_active()
            assert written == [(BUFFER_FRAMES, SILENT_FLAG)]
            started = com.m_calls.index((SILENCE_CLIENT, Wasapi.SLOT_AC_START))
            assert com.m_calls.index((RENDER, Wasapi.SLOT_ARC_RELEASE_BUFFER)) < started
            assert keeper.m_pump_silence()  # 480 frames were played
            assert keeper.m_pump_silence()  # the buffer is full
            assert not keeper.m_pump_silence()  # Windows hands out no buffer
            assert not keeper.m_pump_silence()  # Windows does not say what is free
            assert asked == [BUFFER_FRAMES, 480]
            assert written == [(BUFFER_FRAMES, SILENT_FLAG), (480, SILENT_FLAG)]
            assert keeper.m_stop() and not keeper.m_is_active()
            assert not keeper.m_pump_silence()
            assert keeper.m_stop()
            assert sorted(com.m_released) == sorted([ENUMERATOR, DEVICE, SILENCE_CLIENT, RENDER])
        except Exception:
            raise
        finally:
            pass

    def test_the_silence_gives_up_when_windows_refuses_its_start(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An error, no active stream, and every object given back once."""
        try:
            com = self.c_Script(monkeypatch, SILENCE_CLIENT)
            com.m_on(SILENCE_CLIENT, Wasapi.SLOT_AC_START, REFUSED)
            keeper = WasapiSilentRenderKeeper("speaker")
            started = keeper.m_start()
            assert started.m_is_err()
            assert started.m_get_message() == Wasapi.MSG_SILENT_KEEPER_UNAVAIL
            assert not keeper.m_is_active() and not keeper.m_pump_silence()
            assert sorted(com.m_released) == sorted([ENUMERATOR, DEVICE, SILENCE_CLIENT, RENDER])
        except Exception:
            raise
        finally:
            pass
