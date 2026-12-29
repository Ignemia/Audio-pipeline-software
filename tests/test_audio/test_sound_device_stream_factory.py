"""Real PortAudio classes on a fake sound library: opening, fallbacks, start, stop, close."""

import sys
import weakref

import numpy as np
import pytest

from src.audio import (
    AudioEngineConstants,
    DeviceConstants,
    DeviceJsonKeys,
    HardwareOutputStreamService,
    IManagedAudioStream,
    MasterOutputConstants,
    SoundDeviceBackendProvider,
    SoundDeviceManagedStream,
    SoundDeviceStreamFactory,
)
from src.dsp_core import ServiceResult
from tests.support.fake_sound_device_module import FakeSoundDeviceModule as Library

RATE = 48000
BLOCK = 128
AUTO = AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE
OUTPUTS = MasterOutputConstants


class TestSoundDeviceStreamFactory:
    """TESTS-AUDIO-05: what is asked of PortAudio, and what is tried when it refuses."""

    @pytest.fixture(name="library")
    def m_library(self, monkeypatch: pytest.MonkeyPatch) -> Library:
        """Return the fake library, which also replaces the real one of this process."""
        try:
            library = Library()
            monkeypatch.setitem(sys.modules, "sounddevice", library.m_package)
            monkeypatch.setattr(SoundDeviceManagedStream, "OPEN_STREAMS", weakref.WeakSet())
            return library
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Hear(
        _samples: np.ndarray, _frames: int, _time_info: object, _status: object
    ) -> bool:
        """Stand in for the callback of the engine."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_OpenInput(cls, device: int | None) -> ServiceResult[IManagedAudioStream]:
        """Open a microphone the way the engine does."""
        try:
            return SoundDeviceStreamFactory().m_open_input_stream(device, RATE, BLOCK, cls.c_Hear)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_OpenOutput(
        cls, device: int, channels: int = MasterOutputConstants.OUTPUT_CHANNELS
    ) -> ServiceResult[IManagedAudioStream]:
        """Open a speaker or cable the way the output does."""
        try:
            return SoundDeviceStreamFactory().m_open_output_stream(
                device, RATE, BLOCK, channels, cls.c_Hear
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("refused_channels", "refused_blocks", "attempts"),
        [
            (set(), set(), [(1, BLOCK)]),
            ({1}, set(), [(1, BLOCK), (2, BLOCK)]),
            (set(), {BLOCK}, [(1, BLOCK), (2, BLOCK), (1, AUTO)]),
            ({1}, {BLOCK}, [(1, BLOCK), (2, BLOCK), (1, AUTO), (2, AUTO)]),
        ],
        ids=["accepted", "no_mono", "own_block_size", "no_mono_and_own_block_size"],
    )
    def test_a_microphone_is_opened_with_the_first_settings_it_takes(
        self,
        library: Library,
        refused_channels: set[int],
        refused_blocks: set[int],
        attempts: list[tuple[int, int]],
    ) -> None:
        """Mono at our block size first, then stereo, then the block size of the driver."""
        try:
            library.m_refused_channels = refused_channels
            library.m_refused_block_sizes = refused_blocks
            opened = self.c_OpenInput(Library.STEREO_MIC)
            assert opened.m_is_ok()
            assert library.m_attempts == attempts
            [stream] = library.m_streams
            channels, block_size = attempts[-1]
            assert stream.m_handle.samplerate == RATE
            assert stream.m_settings == {
                "device": Library.STEREO_MIC,
                "blocksize": block_size,
                "channels": channels,
                "dtype": "float32",
                "latency": AudioEngineConstants.CAPTURE_RESERVE_MS / 1000.0,
                "callback": self.c_Hear,
            }
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("block", "whole_buffer", "delay_ms"),
        [(128, 2048, 128 / 48 + 10.0), (4096, 8192, 8192 / 48)],
    )
    def test_the_room_for_late_callbacks_is_not_shown_as_delay(
        self, library: Library, block: int, whole_buffer: int, delay_ms: float
    ) -> None:
        """KD-072: PortAudio reports the whole buffer, a block and the longer of block and 40 ms."""
        try:
            mic = library.m_query_devices(Library.STEREO_MIC)
            mic[DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.010
            opened = SoundDeviceStreamFactory().m_open_input_stream(
                Library.STEREO_MIC, RATE, block, self.c_Hear
            )
            library.m_streams[0].m_handle.latency = whole_buffer / RATE
            stream = opened.m_get_data()
            assert stream is not None
            assert stream.m_get_latency_ms() == pytest.approx(delay_ms)
            assert stream.m_get_capture_buffer_ms() == pytest.approx(whole_buffer / 48)
        except Exception:
            raise
        finally:
            pass

    def test_only_wasapi_gets_room_for_late_callbacks(self, library: Library) -> None:
        """Other systems fill the whole buffer before they call back: there it would delay."""
        try:
            opened = self.c_OpenInput(Library.MONO_MIC).m_get_data()
            assert opened is not None
            [stream] = library.m_streams
            assert stream.m_settings["latency"] is None  # the default of the device
            stream.m_handle.latency = 0.180
            assert opened.m_get_latency_ms() == pytest.approx(180.0)
            assert opened.m_get_capture_buffer_ms() == 0.0  # one of several buffers: unknown
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("default_mic", [Library.MONO_MIC, Library.STEREO_MIC])
    def test_the_default_microphone_is_asked_for_its_channels(
        self, library: Library, default_mic: int, logged_failures: list[str]
    ) -> None:
        """A mono microphone is never opened in stereo; the last reason is logged."""
        try:
            library.m_package.default.device = [default_mic, None]
            library.m_refused_channels = {1, 2}
            opened = self.c_OpenInput(None)
            assert opened.m_is_err() and opened.m_get_data() is None
            is_stereo = default_mic == Library.STEREO_MIC
            assert {channels for channels, _ in library.m_attempts} == (
                {1, 2} if is_stereo else {1}
            )
            last_reason = f"Invalid number of channels: {2 if is_stereo else 1}"
            assert opened.m_get_message() == AudioEngineConstants.MSG_INPUT_OPEN_FAILED
            assert any(last_reason in entry for entry in logged_failures)
            assert library.m_streams == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("device", "conversion", "latency"),
        [
            (Library.WASAPI_SPEAKERS, {"auto_convert": True}, OUTPUTS.WASAPI_LATENCY_S),
            (Library.MME_SPEAKERS, None, OUTPUTS.LATENCY_HINT),
        ],
    )
    def test_only_wasapi_converts_the_rate_and_gets_the_longer_buffer(
        self,
        library: Library,
        device: int,
        conversion: dict[str, bool] | None,
        latency: float | str,
    ) -> None:
        """Shared WASAPI refuses a foreign rate without it; the others keep their own buffer."""
        try:
            assert self.c_OpenOutput(device).m_is_ok()
            [stream] = library.m_streams
            assert stream.m_handle.samplerate == RATE
            assert stream.m_settings == {
                "device": device,
                "blocksize": BLOCK,
                "channels": 2,
                "dtype": "float32",
                "latency": latency,
                "extra_settings": conversion,
                "callback": self.c_Hear,
            }
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("wanted", "refused", "tried", "is_open"),
        [
            (2, {2}, [2, 1], True),
            (2, {1, 2}, [2, 1], False),
            (1, {1}, [1], False),
        ],
    )
    def test_a_speaker_falls_back_to_mono(
        self,
        library: Library,
        logged_failures: list[str],
        wanted: int,
        refused: set[int],
        tried: list[int],
        is_open: bool,
    ) -> None:
        """Mono is tried once, after the wanted channels."""
        try:
            library.m_refused_channels = refused
            opened = self.c_OpenOutput(Library.WASAPI_SPEAKERS, wanted)
            assert opened.m_is_ok() is is_open
            assert [channels for channels, _ in library.m_attempts] == tried
            assert is_open or opened.m_get_message() == OUTPUTS.MSG_OPEN_FAILED
            reason = "Invalid number of channels: 1"
            assert is_open or any(reason in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass

    def test_the_voice_reaches_a_mono_speaker(self, library: Library) -> None:
        """The output on the real classes: opened, started, played in one channel, closed."""
        library.m_refused_channels = {2}
        sink = HardwareOutputStreamService(SoundDeviceStreamFactory())
        try:
            assert sink.m_open(Library.MME_SPEAKERS, "Old Speakers", RATE, BLOCK).m_is_ok()
            [stream] = library.m_streams
            assert stream.m_is_active()
            for _ in range(16):
                sink.m_push_block(np.full(BLOCK, 0.5, dtype=np.float32))
            played = np.zeros((BLOCK, 1), dtype=np.float32)
            for _ in range(3):  # the first two fade in
                assert stream.m_call_back(played)
            np.testing.assert_allclose(played, 0.5, atol=1e-3)
            assert sink.m_close()
            assert stream.m_closed and not SoundDeviceManagedStream.s_HasOpenStream()
        except Exception:
            raise
        finally:
            sink.m_close()

    def test_start_stop_and_close_reach_the_device(self, library: Library) -> None:
        """The wrapper passes each call on and reads the state of the device."""
        try:
            stream = self.c_OpenInput(Library.STEREO_MIC).m_get_data()
            assert stream is not None
            [device] = library.m_streams
            assert not stream.m_is_active() and SoundDeviceManagedStream.s_HasOpenStream()
            assert stream.m_start() and device.m_is_active() and stream.m_is_active()
            assert stream.m_stop() and not device.m_is_active() and not stream.m_is_active()
            assert stream.m_close() and device.m_closed
            assert not SoundDeviceManagedStream.s_HasOpenStream()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("step", ["start", "stop", "close"])
    def test_a_refused_step_is_false_and_raises_nothing(self, library: Library, step: str) -> None:
        """An unplugged device fails every call; one that fails to close counts as gone."""
        try:
            stream = self.c_OpenInput(Library.STEREO_MIC).m_get_data()
            assert stream is not None
            library.m_streams[0].m_failing_steps.add(step)
            steps = {"start": stream.m_start, "stop": stream.m_stop, "close": stream.m_close}
            assert steps[step]() is False
            assert SoundDeviceManagedStream.s_HasOpenStream() is (step != "close")
        except Exception:
            raise
        finally:
            pass

    def test_a_stream_that_has_ended_by_itself_counts_as_stopped(self, library: Library) -> None:
        """XTHREAD-09: PortAudio calls a second stop an error; nothing is wrong with it."""
        try:
            stream = self.c_OpenInput(Library.STEREO_MIC).m_get_data()
            assert stream is not None and stream.m_start()
            library.m_streams[0].m_handle.active = False
            assert stream.m_stop() and stream.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_the_backend_passes_on_what_the_library_lists(self, library: Library) -> None:
        """Host APIs, devices and defaults; a direction without a default device is -1."""
        try:
            backend = SoundDeviceBackendProvider()
            names = [api["name"] for api in backend.m_query_host_apis()]
            assert names == ["MME", "Windows WASAPI"]
            assert backend.m_query_devices().m_get_data() == library.m_query_devices()
            missing = DeviceConstants.INVALID_DEVICE_INDEX
            assert backend.m_get_default_indices() == (Library.MONO_MIC, missing)
            library.m_package.default.device = [None, Library.WASAPI_SPEAKERS]
            assert backend.m_get_default_indices() == (missing, Library.WASAPI_SPEAKERS)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("device", "channels", "rate", "is_input", "is_accepted"),
        [
            (Library.STEREO_MIC, 2, RATE, True, True),
            (Library.MONO_MIC, 2, RATE, True, False),
            (Library.STEREO_MIC, 1, 44100, True, False),
            (Library.STEREO_MIC, 1, RATE, False, False),
            (Library.WASAPI_SPEAKERS, 2, RATE, False, True),
            (Library.WASAPI_SPEAKERS, 1, RATE, True, False),
        ],
    )
    def test_settings_are_checked_in_the_right_direction(
        self,
        library: Library,
        device: int,
        channels: int,
        rate: int,
        is_input: bool,
        is_accepted: bool,
    ) -> None:
        """A microphone is asked as input and a speaker as output, and nothing is opened."""
        try:
            backend = SoundDeviceBackendProvider()
            assert backend.m_check_settings(device, channels, rate, is_input) is is_accepted
            assert library.m_streams == []
        except Exception:
            raise
        finally:
            pass
