"""Unit tests for DeviceDiscoveryService using a mock IAudioBackendProvider."""

from src.audio import (
    AudioDeviceDirection,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    HostApiType,
    IAudioBackendProvider,
)


class MockAudioBackendProvider(IAudioBackendProvider):
    """Deterministic hardware-free audio backend stub."""

    def __init__(self) -> None:
        self.refresh_calls: int = 0
        self.host_apis: list[dict[str, object]] = [
            {"name": "MME"},
            {"name": "Windows WASAPI"},
        ]
        self.devices: list[dict[str, object]] = [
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
        self.supported_map: dict[int, set[int]] = {
            1: {48000, 44100},
            2: set(),  # Forces fallback to default_samplerate (16000)
            3: {48000},
            4: {48000, 44100, 16000},
        }

    def m_query_host_apis(self) -> list[dict[str, object]]:
        return list(self.host_apis)

    def m_query_devices(self) -> list[dict[str, object]]:
        return list(self.devices)

    def m_get_default_indices(self) -> tuple[int, int]:
        return (1, 3)

    def m_check_settings(
        self,
        device_index: int,
        channels: int,
        sample_rate: int,
        is_input: bool,
    ) -> bool:
        _ = (channels, is_input)
        return sample_rate in self.supported_map.get(device_index, set())

    def m_refresh_backend(self) -> bool:
        self.refresh_calls += 1
        return True


class TestDeviceDiscoveryService:
    """Validates WASAPI filtering, rate probing, lookups, and REST payload serialization."""

    def test_scan_filters_to_wasapi_and_probes_rates(self) -> None:
        backend = MockAudioBackendProvider()
        svc = DeviceDiscoveryService(backend=backend)
        res = svc.m_scan_devices(force_refresh=False)

        assert res.m_is_ok()
        devices = res.m_get_data()
        assert devices is not None
        # MME duplicate at index 0 must be excluded
        assert len(devices) == 4
        assert all(d.m_get_host_api() == HostApiType.WASAPI for d in devices)

        mv7 = svc.m_find_device_by_index(1).m_get_data()
        assert mv7 is not None
        assert mv7.m_get_supported_rates() == (48000, 44100)
        assert mv7.m_is_default() is True

        # Device 2 fails all probes -> falls back to default_samplerate 16000
        legacy = svc.m_find_device_by_index(2).m_get_data()
        assert legacy is not None
        assert legacy.m_get_supported_rates() == (16000,)

        # Duplex device appears in both inputs and outputs
        duplex = svc.m_find_device_by_index(4).m_get_data()
        assert duplex is not None
        assert duplex.m_get_direction() == AudioDeviceDirection.DUPLEX
        assert len(svc.m_get_input_devices()) == 3
        assert len(svc.m_get_output_devices()) == 2

    def test_find_by_name_and_default_input_and_refresh(self) -> None:
        backend = MockAudioBackendProvider()
        svc = DeviceDiscoveryService(backend=backend)
        svc.m_scan_devices(force_refresh=True)
        assert backend.refresh_calls == 1

        def_in = svc.m_get_default_input().m_get_data()
        assert def_in is not None
        assert def_in.m_get_index() == 1

        found_sub = svc.m_find_device_by_name("scarlett", AudioDeviceDirection.INPUT)
        assert found_sub.m_is_ok()
        found_data = found_sub.m_get_data()
        assert found_data is not None
        assert found_data.m_get_index() == 4

        missing = svc.m_find_device_by_name("NonExistentMic", AudioDeviceDirection.INPUT)
        assert missing.m_is_err()

    def test_build_api_payload_structure(self) -> None:
        svc = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        svc.m_scan_devices()
        payload = svc.m_build_api_payload()

        assert payload[DeviceJsonKeys.HOST_API] == HostApiType.WASAPI.value
        assert payload[DeviceJsonKeys.DEFAULT_INPUT_INDEX] == 1
        assert payload[DeviceJsonKeys.DEFAULT_OUTPUT_INDEX] == 3
        inputs = payload[DeviceJsonKeys.INPUTS]
        assert isinstance(inputs, list)
        assert len(inputs) == 3
        assert DeviceJsonKeys.SUPPORTED_RATES in inputs[0]

    def test_host_api_default_indices_override_mme_global_defaults(self) -> None:
        backend = MockAudioBackendProvider()
        backend.host_apis = [
            {"name": "MME", "default_input_device": 0, "default_output_device": 3},
            {"name": "Windows WASAPI", "default_input_device": 2, "default_output_device": 3},
        ]
        # Global MME default points to index 0 (not WASAPI)
        backend.m_get_default_indices = lambda: (0, 3)  # type: ignore[method-assign]

        svc = DeviceDiscoveryService(backend=backend)
        res = svc.m_scan_devices(force_refresh=False)
        assert res.m_is_ok()

        def_in = svc.m_get_default_input().m_get_data()
        assert def_in is not None
        assert def_in.m_get_index() == 2
        assert def_in.m_is_default() is True
        payload = svc.m_build_api_payload()
        assert payload[DeviceJsonKeys.DEFAULT_INPUT_INDEX] == 2
