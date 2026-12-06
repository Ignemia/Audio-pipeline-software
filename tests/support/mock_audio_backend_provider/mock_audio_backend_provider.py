"""Deterministic hardware-free IAudioBackendProvider test stub."""

from src.audio import IAudioBackendProvider


class MockAudioBackendProvider(IAudioBackendProvider):
    """Deterministic hardware-free audio backend stub."""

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
                },
                {
                    "name": "Scarlett 2i2 Duplex",
                    "hostapi": 1,
                    "max_input_channels": 2,
                    "max_output_channels": 2,
                    "default_samplerate": 48000.0,
                },
            ]
            self.m_supported_map: dict[int, set[int]] = {
                1: {48000, 44100},
                2: set(),
                3: {48000},
                4: {48000, 44100, 16000},
            }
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

    def m_query_devices(self) -> list[dict[str, object]]:
        """Return shallow copy of configured device descriptors."""
        try:
            return list(self.m_devices)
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
        """Report whether configured device supports the probed sample rate."""
        try:
            _ = (channels, is_input)
            return sample_rate in self.m_supported_map.get(device_index, set())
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
