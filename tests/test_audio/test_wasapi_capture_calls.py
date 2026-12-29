"""WASAPI capture and setup paths against scripted COM calls: what is called, in which order."""

import ctypes
import sys
from contextlib import nullcontext
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.audio import (
    WasapiComVtableCaller,
    WasapiLoopbackEnumerator,
    WasapiLoopbackStream,
    WasapiLoopbackStreamFactory,
    WasapiMixFormat,
    WasapiRenderEndpoint,
    WaveFormatExStruct,
)
from src.audio import WasapiLoopbackConstants as Wasapi
from src.audio.wasapi_loopback_enumerator import wasapi_loopback_enumerator as enum_mod
from src.audio.wasapi_loopback_stream import utils as stream_utils
from src.audio.wasapi_loopback_stream import wasapi_loopback_stream as stream_mod
from src.audio.wasapi_silent_render_keeper import utils as keeper_utils
from src.dsp_core import ServiceResult
from tests.support.scripted_com_calls import ScriptedComCalls

CAPTURE = 0x10
CLIENT = 0x20
FALLBACK = 0x21
DEVICE = 0x30
RENDER = 0x40
NEXT = (CAPTURE, Wasapi.SLOT_ACC_GET_NEXT_PACKET)
GET = (CAPTURE, Wasapi.SLOT_ACC_GET_BUFFER)
RELEASE = (CAPTURE, Wasapi.SLOT_ACC_RELEASE_BUFFER)


class TestWasapiCaptureCalls:
    """No audio device and no COM object is touched."""

    @staticmethod
    def c_Packet(samples: np.ndarray, flags: int, released: list[int]) -> Any:
        """An answer of GetBuffer: stereo frames with these flags; also notes their count."""
        try:
            frames = samples.shape[0] // 2
            write = ScriptedComCalls.s_Set({0: samples.ctypes.data, 1: frames, 2: flags})
            released.append(frames)
            return write
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Drain() -> Any:
        """Drain the scripted capture client as stereo float32."""
        try:
            return stream_utils.Audio_Drain_Capture_Packets(
                ctypes.c_void_p(CAPTURE), 1920, WasapiMixFormat(48000, 2, 32, 8, True)
            )
        except Exception:
            raise
        finally:
            pass

    def test_queued_packets_are_merged_and_every_buffer_given_back(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Sound, a silent one and one after a gap: one packet, each buffer released."""
        try:
            com = ScriptedComCalls(monkeypatch)
            sound = np.full(8, 0.5, np.float32)
            silent = np.full(12, 0.9, np.float32)  # flagged silent: its bytes must not be read
            after_gap = np.full(4, 0.25, np.float32)
            given_back: list[int] = []
            expected_frames: list[int] = []
            com.m_on(
                *NEXT, *[ScriptedComCalls.s_Set({0: frames}) for frames in (4, 6, 2, 0)]
            )
            com.m_on(
                *GET,
                self.c_Packet(sound, 0, expected_frames),
                self.c_Packet(silent, Wasapi.AUDCLNT_BUFFERFLAGS_SILENT, expected_frames),
                self.c_Packet(
                    after_gap, Wasapi.AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY, expected_frames
                ),
            )
            com.m_on(*RELEASE, lambda arguments: given_back.append(arguments[0]) or 0)
            packet = self.c_Drain()
            assert not packet.m_is_error and not packet.m_is_silent
            assert packet.m_is_discontinuity
            np.testing.assert_array_equal(packet.m_samples, [0.5] * 4 + [0.0] * 6 + [0.25] * 2)
            assert given_back == expected_frames == [4, 6, 2]
            assert com.m_calls == [NEXT, *[GET, RELEASE, NEXT] * 3]
        except Exception:
            raise
        finally:
            pass

    def test_one_read_empties_a_full_buffer_at_the_highest_rate(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """QUALITY-AUDIO-28: sound left behind by a read would stay late for good at 192 kHz."""
        try:
            com = ScriptedComCalls(monkeypatch)
            period = np.zeros(2 * 1920, np.float32)  # 10 ms at 192 kHz, stereo
            com.m_on(*NEXT, *[ScriptedComCalls.s_Set({0: frames}) for frames in [1920] * 10 + [0]])
            com.m_on(*GET, *[self.c_Packet(period, 0, []) for _ in range(10)])
            com.m_on(*RELEASE, lambda _arguments: 0)
            packet = stream_utils.Audio_Drain_Capture_Packets(
                ctypes.c_void_p(CAPTURE),
                Wasapi.MAX_PACKET_FRAMES,
                WasapiMixFormat(192000, 2, 32, 8, True),
            )
            assert packet.m_frame_count() == 19200
        except Exception:
            raise
        finally:
            pass

    def test_a_packet_that_cannot_be_decoded_is_still_given_back(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A buffer that is kept would stop the capture for good."""
        try:
            com = ScriptedComCalls(monkeypatch)

            def fail(*_args: object) -> np.ndarray:
                """Break while the buffer is held."""
                raise ValueError("bad format")

            monkeypatch.setattr(stream_utils, "Audio_Decode_Loopback_Bytes", fail)
            com.m_on(*NEXT, ScriptedComCalls.s_Set({0: 4}))
            com.m_on(*GET, self.c_Packet(np.zeros(8, np.float32), 0, []))
            assert self.c_Drain().m_is_error
            assert com.m_calls == [NEXT, GET, RELEASE]
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_buffer_is_an_error_and_is_not_released(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nothing was handed out, so nothing is given back."""
        try:
            com = ScriptedComCalls(monkeypatch)
            com.m_on(*NEXT, ScriptedComCalls.s_Set({0: 4}))
            com.m_on(*GET, ScriptedComCalls.s_Set({}, hresult=-1))
            assert self.c_Drain().m_is_error
            assert com.m_calls == [NEXT, GET]
        except Exception:
            raise
        finally:
            pass

    def test_a_client_without_event_wake_up_is_replaced_by_a_polling_one(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Event setup fails: event closed, first client released, second one initialized."""
        try:
            com = ScriptedComCalls(monkeypatch)
            closed: list[bool] = []
            event = SimpleNamespace(
                m_is_open=lambda: True,
                m_get_handle=lambda: 99,
                m_close=lambda: closed.append(True),
            )
            asked: list[tuple[int, int]] = []  # flags, buffer length
            monkeypatch.setattr(stream_utils, "NamedEvent", lambda **_: event)
            com.m_on(DEVICE, Wasapi.SLOT_DEV_ACTIVATE, ScriptedComCalls.s_Set({3: FALLBACK}))
            for client in (CLIENT, FALLBACK):
                com.m_on(
                    client,
                    Wasapi.SLOT_AC_INITIALIZE,
                    lambda args: asked.append((args[1], args[2])) or 0,
                )
            com.m_on(CLIENT, Wasapi.SLOT_AC_SET_EVENT_HANDLE, ScriptedComCalls.s_Set({}, -1))
            result = stream_utils.Audio_Init_Event_Or_Polling_Client(
                WasapiRenderEndpoint(ctypes.c_void_p(DEVICE)),
                ctypes.c_void_p(CLIENT),
                ctypes.c_void_p(1),
            )
            handles = result.m_get_data()
            assert handles is not None and handles.m_event is None
            assert handles.m_client.value == FALLBACK
            assert closed == [True] and com.m_released == [CLIENT]
            assert com.m_calls == [
                (CLIENT, Wasapi.SLOT_AC_INITIALIZE),
                (CLIENT, Wasapi.SLOT_AC_SET_EVENT_HANDLE),
                (DEVICE, Wasapi.SLOT_DEV_ACTIVATE),
                (FALLBACK, Wasapi.SLOT_AC_INITIALIZE),
            ]
            loopback = Wasapi.AUDCLNT_STREAMFLAGS_LOOPBACK
            buffer_hns = 1_000_000  # 100 ms, as long as the app was seen to stall (KD-068)
            assert asked == [
                (loopback | Wasapi.AUDCLNT_STREAMFLAGS_EVENTCALLBACK, buffer_hns),
                (loopback, buffer_hns),
            ]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("bits", "is_float", "is_supported"),
        [
            (32, True, True),
            (16, False, True),
            (24, False, True),
            (32, False, True),
            (64, True, False),
            (16, True, False),
            (8, False, False),
        ],
    )
    def test_only_formats_the_capture_can_decode_are_supported(
        self, bits: int, is_float: bool, is_supported: bool
    ) -> None:
        """A format it cannot decode is an error, never sound that reads as silence."""
        try:
            mix_format = WasapiMixFormat(48000, 2, bits, bits // 4, is_float)
            assert mix_format.m_is_supported() is is_supported
        except Exception:
            raise
        finally:
            pass

    def test_a_speaker_with_an_unknown_format_is_not_opened(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The error names the format, and every object is given back."""
        try:
            com = ScriptedComCalls(monkeypatch)
            mix = WaveFormatExStruct(
                wFormatTag=Wasapi.WAVE_FORMAT_IEEE_FLOAT, nChannels=2, wBitsPerSample=64
            )
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(stream_mod, "WindowsComApartmentScope", nullcontext)
            endpoint = WasapiRenderEndpoint(ctypes.c_void_p(DEVICE))
            monkeypatch.setattr(
                WasapiRenderEndpoint, "s_Open", lambda _id: ServiceResult.s_Ok(endpoint)
            )
            com.m_on(DEVICE, Wasapi.SLOT_DEV_ACTIVATE, ScriptedComCalls.s_Set({3: CLIENT}))
            com.m_on(
                CLIENT,
                Wasapi.SLOT_AC_GET_MIX_FORMAT,
                ScriptedComCalls.s_Set({0: ctypes.addressof(mix)}),
            )
            opened = WasapiLoopbackStream("speaker").m_open()
            assert opened.m_is_err()
            assert "64 bits, float" in opened.m_get_message()
            assert com.m_released == [CLIENT, DEVICE]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("has_capture_client", [True, False])
    def test_a_speaker_is_opened_and_every_object_given_back(
        self, monkeypatch: pytest.MonkeyPatch, has_capture_client: bool
    ) -> None:
        """Enumerator and device go at once, the clients on close or when the opening fails."""
        try:
            com = ScriptedComCalls(monkeypatch)
            enumerator = 0x100
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(stream_mod, "WindowsComApartmentScope", nullcontext)
            closed: list[bool] = []
            event = SimpleNamespace(
                m_is_open=lambda: True,
                m_get_handle=lambda: 99,
                m_close=lambda: closed.append(True),
            )
            monkeypatch.setattr(stream_utils, "NamedEvent", lambda **_: event)
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                lambda: ServiceResult.s_Ok(ctypes.c_void_p(enumerator)),
            )
            mix = WaveFormatExStruct(
                wFormatTag=Wasapi.WAVE_FORMAT_IEEE_FLOAT,
                nChannels=2,
                nSamplesPerSec=44100,
                nBlockAlign=8,
                wBitsPerSample=32,
            )
            com.m_on(enumerator, Wasapi.SLOT_GET_DEVICE, ScriptedComCalls.s_Set({1: DEVICE}))
            com.m_on(DEVICE, Wasapi.SLOT_DEV_ACTIVATE, ScriptedComCalls.s_Set({3: CLIENT}))
            com.m_on(
                CLIENT,
                Wasapi.SLOT_AC_GET_MIX_FORMAT,
                ScriptedComCalls.s_Set({0: ctypes.addressof(mix)}),
            )
            capture_client = CAPTURE if has_capture_client else 0
            com.m_on(
                CLIENT, Wasapi.SLOT_AC_GET_SERVICE, ScriptedComCalls.s_Set({1: capture_client})
            )
            stream = WasapiLoopbackStream("speaker")
            assert stream.m_open().m_is_ok() is has_capture_client
            assert stream.m_get_native_sample_rate() == 44100
            assert stream.m_get_device_period_frames() == 441
            if has_capture_client:
                assert com.m_released == [enumerator, DEVICE]
                assert stream.m_is_event_driven()
                stream.m_close()
                assert com.m_released == [enumerator, DEVICE, CAPTURE, CLIENT]
            else:
                assert com.m_released == [enumerator, DEVICE, CLIENT]
            assert closed == [True]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("hresult", "period_hns", "frames"),
        [(0, 100_000, 480), (-1, 100_000, 480), (0, 0, 480), (0, 30_000, 144), (0, 1, 16)],
    )
    def test_the_device_period_is_given_in_frames(
        self, monkeypatch: pytest.MonkeyPatch, hresult: int, period_hns: int, frames: int
    ) -> None:
        """No answer counts as 10 ms; the result never falls below the minimum."""
        try:
            com = ScriptedComCalls(monkeypatch)
            com.m_on(
                CLIENT,
                Wasapi.SLOT_AC_GET_DEVICE_PERIOD,
                ScriptedComCalls.s_Set({0: period_hns}, hresult),
            )
            pointer = ctypes.c_void_p(CLIENT)
            assert stream_utils.Audio_Query_Period_Frames(pointer, 48000) == frames
        except Exception:
            raise
        finally:
            pass

    def test_the_render_devices_are_listed_with_the_default_first(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Two endpoints: ids, mix format, default first, every object released."""
        try:
            com = ScriptedComCalls(monkeypatch)
            enumerator, collection, first, second = 0x100, 0x200, 0x300, 0x400
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(enum_mod, "WindowsComApartmentScope", nullcontext)
            monkeypatch.setattr(
                ctypes,
                "windll",
                SimpleNamespace(ole32=SimpleNamespace(PropVariantClear=lambda _value: 0)),
                raising=False,
            )
            monkeypatch.setattr(
                enum_mod.WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                lambda: ServiceResult.s_Ok(ctypes.c_void_p(enumerator)),
            )
            mix = WaveFormatExStruct(nChannels=6, nSamplesPerSec=44100)
            com.m_on(
                enumerator,
                Wasapi.SLOT_GET_DEFAULT_ENDPOINT,
                ScriptedComCalls.s_Set({2: second}),
            )
            found = ScriptedComCalls.s_Set({2: collection})
            com.m_on(enumerator, Wasapi.SLOT_ENUM_ENDPOINTS, found)
            com.m_on(collection, Wasapi.SLOT_COLL_GET_COUNT, ScriptedComCalls.s_Set({0: 2}))
            com.m_on(
                collection,
                Wasapi.SLOT_COLL_ITEM,
                ScriptedComCalls.s_Set({1: first}),
                ScriptedComCalls.s_Set({1: second}),
            )
            com.m_on(first, Wasapi.SLOT_DEV_ACTIVATE, ScriptedComCalls.s_Set({}, hresult=-1))
            com.m_on(first, Wasapi.SLOT_DEV_GET_ID, ScriptedComCalls.s_Set({0: "id-a"}))
            com.m_on(second, Wasapi.SLOT_DEV_GET_ID, ScriptedComCalls.s_Set({0: "id-b"}))
            com.m_on(second, Wasapi.SLOT_DEV_ACTIVATE, ScriptedComCalls.s_Set({3: second + 1}))
            com.m_on(
                second + 1,
                Wasapi.SLOT_AC_GET_MIX_FORMAT,
                ScriptedComCalls.s_Set({0: ctypes.addressof(mix)}),
            )
            listed = WasapiLoopbackEnumerator().m_enumerate_render_devices().m_get_data()
            assert listed is not None
            assert [device.m_endpoint_id for device in listed] == ["id-b", "id-a"]
            assert [device.m_is_default for device in listed] == [True, False]
            assert listed[0].m_sample_rate == 44100
            assert listed[0].m_to_dict()["channels"] == 6
            assert listed[1].m_sample_rate is None  # it did not answer: not "48 kHz"
            assert listed[1].m_to_dict()["channels"] is None
            opened = {enumerator, collection, first, second, second + 1}
            assert opened <= set(com.m_released)
        except Exception:
            raise
        finally:
            pass

    def test_a_list_without_a_length_is_a_failed_scan(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ARCH-AUDIO-03: a refused GetCount is an error with its code, not "no speakers"."""
        try:
            com = ScriptedComCalls(monkeypatch)
            enumerator, collection = 0x100, 0x200
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(enum_mod, "WindowsComApartmentScope", nullcontext)
            monkeypatch.setattr(
                enum_mod.WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                lambda: ServiceResult.s_Ok(ctypes.c_void_p(enumerator)),
            )
            refused = ScriptedComCalls.s_Set({}, hresult=-1)
            com.m_on(enumerator, Wasapi.SLOT_GET_DEFAULT_ENDPOINT, refused)
            found = ScriptedComCalls.s_Set({2: collection})
            com.m_on(enumerator, Wasapi.SLOT_ENUM_ENDPOINTS, found)
            com.m_on(
                collection, Wasapi.SLOT_COLL_GET_COUNT, ScriptedComCalls.s_Set({}, hresult=-1)
            )
            listed = WasapiLoopbackStreamFactory().m_list_render_devices()
            assert listed.m_is_err() and "0xFFFFFFFF" in listed.m_get_message()
            assert {enumerator, collection} <= set(com.m_released)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("buffer_frames", [1920, 0])
    def test_the_silent_render_client_is_set_up_or_fully_released(
        self, monkeypatch: pytest.MonkeyPatch, buffer_frames: int
    ) -> None:
        """Without a buffer size nothing of it is kept; the device is released either way."""
        try:
            com = ScriptedComCalls(monkeypatch)
            com.m_on(DEVICE, Wasapi.SLOT_DEV_ACTIVATE, ScriptedComCalls.s_Set({3: CLIENT}))
            com.m_on(CLIENT, Wasapi.SLOT_AC_GET_MIX_FORMAT, ScriptedComCalls.s_Set({0: 5}))
            endpoint = WasapiRenderEndpoint(ctypes.c_void_p(DEVICE))
            com.m_on(
                CLIENT, Wasapi.SLOT_AC_GET_BUFFER_SIZE, ScriptedComCalls.s_Set({0: buffer_frames})
            )
            com.m_on(CLIENT, Wasapi.SLOT_AC_GET_SERVICE, ScriptedComCalls.s_Set({1: RENDER}))
            client, render, frames = keeper_utils.Audio_Open_Render_Client(endpoint)
            endpoint.m_release()
            assert frames == buffer_frames
            if buffer_frames:
                assert client is not None and client.value == CLIENT
                assert render is not None and render.value == RENDER
                assert com.m_released == [DEVICE]
            else:
                assert client is None and render is None
                assert sorted(com.m_released) == [CLIENT, DEVICE, RENDER]
            assert [slot for _pointer, slot in com.m_calls] == [
                Wasapi.SLOT_DEV_ACTIVATE,
                Wasapi.SLOT_AC_GET_MIX_FORMAT,
                Wasapi.SLOT_AC_INITIALIZE,
                Wasapi.SLOT_AC_GET_BUFFER_SIZE,
                Wasapi.SLOT_AC_GET_SERVICE,
            ]
        except Exception:
            raise
        finally:
            pass
