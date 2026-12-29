"""Deterministic hardware-free IAudioBackendProvider test stub."""

from src.audio import IAudioBackendProvider
from src.dsp_core import ServiceResult


class MockAudioBackendProvider(IAudioBackendProvider):
    """Deterministic hardware-free audio backend stub.

    A device row carries the rates its driver accepts under RATES; a row without them accepts
    none. A probe also has to fit the direction and channel count of the row, as in PortAudio.
    """

    RATES: str = "supported_samplerates"

    def __init__(self) -> None:
        """Initialize deterministic MME/WASAPI device tables and probe capabilities."""
        try:
            self.m_refresh_calls: int = 0
            self.m_host_apis: list[dict[str, object]] = [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
            ]
            self.m_devices: list[dict[str, object]] = [
                {
                    "name": "Shure MV7",
                    "hostapi": 0,
                    "max_input_channels": 1,
                    "max_output_channels": 0,
                    "default_samplerate": 44100.0,
                },
                {
                    "name": "Shure MV7",
                    "hostapi": 1,
                    "max_input_channels": 2,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                    MockAudioBackendProvider.RATES: {48000, 44100},
                },
                {
                    "name": "Legacy Headset Mic",
                    "hostapi": 1,
                    "max_input_channels": 1,
                    "max_output_channels": 0,
                    "default_samplerate": 16000.0,
                },
                {
                    "name": "Sony INZONE H9 Headphones",
                    "hostapi": 1,
                    "max_input_channels": 0,
                    "max_output_channels": 2,
                    "default_samplerate": 48000.0,
                    MockAudioBackendProvider.RATES: {48000},
                },
                {
                    "name": "Scarlett 2i2 Duplex",
                    "hostapi": 1,
                    "max_input_channels": 2,
                    "max_output_channels": 2,
                    "default_samplerate": 48000.0,
                    MockAudioBackendProvider.RATES: {48000, 44100, 16000},
                },
            ]
            self.m_default_indices: tuple[int, int] = (1, 3)
        except Exception:
            raise
        finally:
            pass

    def m_query_host_apis(self) -> list[dict[str, object]]:
        """Return shallow copy of configured host API descriptors."""
        try:
            return list(self.m_host_apis)
        except Exception:
            raise
        finally:
            pass

    def m_query_devices(self) -> ServiceResult[list[dict[str, object]]]:
        """Return shallow copy of configured device descriptors."""
        try:
            return ServiceResult.s_Ok(list(self.m_devices))
        except Exception:
            raise
        finally:
            pass

    def m_get_default_indices(self) -> tuple[int, int]:
        """Return configured global default (input, output) device indices."""
        try:
            return self.m_default_indices
        except Exception:
            raise
        finally:
            pass

    def m_check_settings(
        self,
        device_index: int,
        channels: int,
        sample_rate: int,
        is_input: bool,
    ) -> bool:
        """Report whether the device takes these channels in this direction at this rate."""
        try:
            if not 0 <= device_index < len(self.m_devices):
                return False
            device = self.m_devices[device_index]
            key = "max_input_channels" if is_input else "max_output_channels"
            limit = device.get(key)
            rates = device.get(MockAudioBackendProvider.RATES)
            if not isinstance(limit, int) or not 1 <= channels <= limit:
                return False
            return isinstance(rates, set) and sample_rate in rates
        except Exception:
            raise
        finally:
            pass

    def m_refresh_backend(self) -> bool:
        """Increment refresh counter and report success."""
        try:
            self.m_refresh_calls += 1
            return True
        except Exception:
            raise
        finally:
            pass
