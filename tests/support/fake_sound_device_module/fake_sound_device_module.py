"""The sounddevice package without hardware: devices, host APIs and streams that can refuse."""

from types import SimpleNamespace
from typing import Any

from tests.support.fake_port_audio_stream import FakePortAudioStream


class FakeSoundDeviceModule:
    """Decides what the driver does; m_package stands in for the imported package.

    Devices: 0 mono microphone (MME), 1 stereo microphone (WASAPI), 2 speakers (MME),
    3 speakers (WASAPI). A driver refuses every channel count and block size in the sets.
    """

    MONO_MIC: int = 0
    STEREO_MIC: int = 1
    MME_SPEAKERS: int = 2
    WASAPI_SPEAKERS: int = 3

    def __init__(self, negotiated_rate: int | None = None) -> None:
        """Start PortAudio; a negotiated rate replaces the one that is asked for."""
        try:
            self.m_refused_channels: set[int] = set()
            self.m_refused_block_sizes: set[int] = set()
            self.m_attempts: list[tuple[int, int]] = []  # channels, block size
            self.m_streams: list[FakePortAudioStream] = []
            self.m_is_up: bool = True
            self.m_failing_starts: int = 0
            self.m_stop_count: int = 0
            self.__m_negotiated_rate: int | None = negotiated_rate
            self.__m_host_apis: tuple[dict[str, object], ...] = (
                {"name": "MME"},
                {"name": "Windows WASAPI"},
            )
            self.__m_devices: list[dict[str, object]] = [
                {
                    "name": name,
                    "hostapi": api,
                    "max_input_channels": mics,
                    "max_output_channels": out,
                }
                for name, api, mics, out in (
                    ("Desk Mic", 0, 1, 0),
                    ("Studio Mic", 1, 2, 0),
                    ("Old Speakers", 0, 0, 2),
                    ("Headphones", 1, 0, 2),
                )
            ]
            self.m_package: SimpleNamespace = SimpleNamespace(
                default=SimpleNamespace(device=[self.MONO_MIC, None]),
                InputStream=self.m_open_stream,
                OutputStream=self.m_open_stream,
                WasapiSettings=dict,
                query_devices=self.m_query_devices,
                query_hostapis=self.m_query_host_apis,
                check_input_settings=self.m_check_input,
                check_output_settings=self.m_check_output,
                _terminate=self.m_terminate,
                _initialize=self.m_initialize,
            )
        except Exception:
            raise
        finally:
            pass

    def m_open_stream(self, **settings: Any) -> SimpleNamespace:
        """Open a stream, or raise when the driver refuses the channels or the block size."""
        try:
            channels, block_size = settings["channels"], settings["blocksize"]
            self.m_attempts.append((channels, block_size))
            if channels in self.m_refused_channels:
                raise RuntimeError(f"Invalid number of channels: {channels}")
            if block_size in self.m_refused_block_sizes:
                raise RuntimeError(f"Invalid block size: {block_size}")
            if self.__m_negotiated_rate is not None:
                settings["samplerate"] = self.__m_negotiated_rate
            stream = FakePortAudioStream(**settings)
            self.m_streams.append(stream)
            return stream.m_handle
        except Exception:
            raise
        finally:
            pass

    def m_query_devices(self, index: int | None = None) -> Any:
        """Return one device record, or all of them."""
        try:
            return list(self.__m_devices) if index is None else self.__m_devices[index]
        except Exception:
            raise
        finally:
            pass

    def m_query_host_apis(self, index: int | None = None) -> Any:
        """Return one host API record, or all of them."""
        try:
            return self.__m_host_apis if index is None else self.__m_host_apis[index]
        except Exception:
            raise
        finally:
            pass

    def m_check_input(self, device: int, channels: int, samplerate: int) -> bool:
        """Raise when the microphone has fewer channels; PortAudio returns nothing useful."""
        try:
            return self.__m_check(device, "max_input_channels", channels, samplerate)
        except Exception:
            raise
        finally:
            pass

    def m_check_output(self, device: int, channels: int, samplerate: int) -> bool:
        """Raise when the speaker has fewer channels."""
        try:
            return self.__m_check(device, "max_output_channels", channels, samplerate)
        except Exception:
            raise
        finally:
            pass

    def __m_check(self, device: int, key: str, channels: int, samplerate: int) -> bool:
        """Refuse a channel count the device lacks and every rate but 48 kHz."""
        try:
            if channels > int(str(self.__m_devices[device][key])) or samplerate != 48000:
                raise RuntimeError("Invalid device settings")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_terminate(self) -> bool:
        """Shut PortAudio down; raises when it is already down, as PortAudio does."""
        try:
            if not self.m_is_up:
                raise RuntimeError("PortAudio not initialized")
            self.m_is_up = False
            self.m_stop_count += 1
            return True
        except Exception:
            raise
        finally:
            pass

    def m_initialize(self) -> bool:
        """Start PortAudio unless a failure is due."""
        try:
            if self.m_failing_starts > 0:
                self.m_failing_starts -= 1
                raise RuntimeError("Error initializing PortAudio")
            self.m_is_up = True
            return True
        except Exception:
            raise
        finally:
            pass
