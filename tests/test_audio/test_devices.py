"""Unit tests for DeviceDiscoveryService using MockAudioBackendProvider."""

from unittest.mock import patch

import pytest

from src.audio import (
    AudioDeviceDirection,
    DeviceConstants,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    HostApiType,
)
from src.diagnostics import RuntimeLog
from src.dsp_core import StatusCode
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider


class TestDeviceDiscoveryService:
    """Validates WASAPI filtering, rate probing, lookups, and REST payload serialization."""

    def test_scan_filters_to_wasapi_and_probes_rates(self) -> None:
        """Verify scan excludes MME duplicates, probes rates, and tracks duplex devices."""
        try:
            backend = MockAudioBackendProvider()
            svc = DeviceDiscoveryService(backend=backend)
            res = svc.m_scan_devices()

            assert res.m_is_ok()
            devices = res.m_get_data()
            assert devices is not None
            assert len(devices) == 4
            assert all(d.m_host_api == HostApiType.WASAPI for d in devices)

            mv7 = svc.m_find_device_by_index(1).m_get_data()
            assert mv7 is not None
            assert mv7.m_supported_rates == (48000, 44100)
            assert mv7.m_is_default is True

            legacy = svc.m_find_device_by_index(2).m_get_data()
            assert legacy is not None
            assert legacy.m_supported_rates == (16000,)

            duplex = svc.m_find_device_by_index(4).m_get_data()
            assert duplex is not None
            direction = duplex.m_to_dict()[DeviceJsonKeys.DIRECTION]
            assert direction == AudioDeviceDirection.DUPLEX.value
            assert len(svc.m_get_input_devices()) == 3
            assert len(svc.m_get_output_devices()) == 2
        except Exception:
            raise
        finally:
            pass

    def test_find_by_name_and_default_input_and_refresh(self) -> None:
        """Verify backend refresh flag, default input resolution, and name substring lookup."""
        try:
            backend = MockAudioBackendProvider()
            svc = DeviceDiscoveryService(backend=backend)
            svc.m_restart_backend_and_scan()
            assert backend.m_refresh_calls == 1

            def_in = svc.m_get_default_input().m_get_data()
            assert def_in is not None
            assert def_in.m_index == 1

            found_sub = svc.m_find_device_by_name("scarlett", AudioDeviceDirection.INPUT)
            assert found_sub.m_is_ok()
            found_data = found_sub.m_get_data()
            assert found_data is not None
            assert found_data.m_index == 4

            missing = svc.m_find_device_by_name("NonExistentMic", AudioDeviceDirection.INPUT)
            assert missing.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_build_api_payload_structure(self) -> None:
        """Verify REST API device payload keys, default indices, and rate fields."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    def test_host_api_default_indices_override_mme_global_defaults(self) -> None:
        """Verify WASAPI host API default indices take precedence over MME global defaults."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = [
                {"name": "MME", "default_input_device": 0, "default_output_device": 3},
                {
                    "name": "Windows WASAPI",
                    "default_input_device": 2,
                    "default_output_device": 3,
                },
            ]
            backend.m_default_indices = (0, 3)

            svc = DeviceDiscoveryService(backend=backend)
            res = svc.m_scan_devices()
            assert res.m_is_ok()

            def_in = svc.m_get_default_input().m_get_data()
            assert def_in is not None
            assert def_in.m_index == 2
            assert def_in.m_is_default is True
            payload = svc.m_build_api_payload()
            assert payload[DeviceJsonKeys.DEFAULT_INPUT_INDEX] == 2
        except Exception:
            raise
        finally:
            pass

    def test_default_input_skips_virtual_os_default_and_picks_physical(self) -> None:
        """Default input skips virtual devices even when one is OS default or first in list."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = [
                {"name": "Windows WASAPI", "default_input_device": 1, "default_output_device": -1},
            ]
            backend.m_devices = [
                {
                    "name": "CABLE Output (VB-Audio Virtual Cable)",
                    "hostapi": 0,
                    "max_input_channels": 2,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
                {
                    "name": (
                        "SteelSeries Sonar - Microphone "
                        "(SteelSeries Sonar Virtual Audio Device)"
                    ),
                    "hostapi": 0,
                    "max_input_channels": 2,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
                {
                    "name": "Microphone (USB microphone)",
                    "hostapi": 0,
                    "max_input_channels": 1,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
                {
                    "name": "Microphone (Steam Streaming Microphone)",
                    "hostapi": 0,
                    "max_input_channels": 1,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
            ]
            backend.m_default_indices = (1, -1)

            svc = DeviceDiscoveryService(backend=backend)
            assert svc.m_scan_devices().m_is_ok()
            def_in = svc.m_get_default_input().m_get_data()
            assert def_in is not None
            assert def_in.m_index == 2
            assert def_in.m_name == "Microphone (USB microphone)"
        except Exception:
            raise
        finally:
            pass

    def test_one_unreadable_entry_does_not_empty_the_list(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """FUNC-AUDIO-07: the odd driver is left out and logged; the default moves on."""
        try:
            logged: list[object] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Warning", lambda *_args, **fields: logged.append(fields["index"])
            )
            backend = MockAudioBackendProvider()
            backend.m_devices[1]["max_input_channels"] = "many"
            svc = DeviceDiscoveryService(backend=backend)
            assert svc.m_scan_devices().m_is_ok()
            assert [d.m_index for d in svc.m_get_cached_devices()] == [2, 3, 4]
            assert logged == [1]
            found = svc.m_get_default_input().m_get_data()
            assert found is not None and found.m_index == 2
            assert svc.m_build_api_payload()[DeviceJsonKeys.DEFAULT_INPUT_INDEX] == 2
        except Exception:
            raise
        finally:
            pass

    def test_default_speakers_with_a_microphone_are_not_the_default_microphone(self) -> None:
        """A device that records and plays, listed first, is the default for playing only."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_devices[1], backend.m_devices[4] = backend.m_devices[4], backend.m_devices[1]
            backend.m_default_indices = (4, 1)
            svc = DeviceDiscoveryService(backend=backend)
            assert svc.m_scan_devices().m_is_ok()
            found = svc.m_get_default_input().m_get_data()
            assert found is not None and found.m_index == 4
        except Exception:
            raise
        finally:
            pass

    def test_default_input_falls_back_to_virtual_when_no_physical_devices(self) -> None:
        """If only virtual input devices exist, m_get_default_input falls back to OS default."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = [
                {"name": "Windows WASAPI", "default_input_device": 1, "default_output_device": -1},
            ]
            backend.m_devices = [
                {
                    "name": "CABLE Output (VB-Audio Virtual Cable)",
                    "hostapi": 0,
                    "max_input_channels": 2,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
                {
                    "name": "Microphone (Steam Streaming Microphone)",
                    "hostapi": 0,
                    "max_input_channels": 1,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
            ]
            backend.m_default_indices = (1, -1)

            svc = DeviceDiscoveryService(backend=backend)
            assert svc.m_scan_devices().m_is_ok()
            def_in = svc.m_get_default_input().m_get_data()
            assert def_in is not None
            assert def_in.m_index == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("names", [("Core Audio",), ("ALSA", "PulseAudio")])
    def test_system_without_wasapi_lists_every_device(self, names: tuple[str, ...]) -> None:
        """macOS and Linux: nothing is filtered out and the global defaults apply."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = [{"name": name} for name in names]
            for index, device in enumerate(backend.m_devices):
                device["hostapi"] = index % len(names)
            backend.m_default_indices = (4, 3)
            svc = DeviceDiscoveryService(backend=backend)

            assert svc.m_scan_devices().m_is_ok()

            assert [d.m_index for d in svc.m_get_cached_devices()] == [0, 1, 2, 3, 4]
            payload = svc.m_build_api_payload()
            assert payload[DeviceJsonKeys.HOST_API] == ", ".join(names)  # the list holds both
            assert payload[DeviceJsonKeys.DEFAULT_INPUT_INDEX] == 4
            assert payload[DeviceJsonKeys.DEFAULT_OUTPUT_INDEX] == 3
        except Exception:
            raise
        finally:
            pass

    def test_system_without_input_device_has_no_default_input(self) -> None:
        """Only outputs: the input list is empty and the default lookup warns."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_devices = [d for d in backend.m_devices if d["max_input_channels"] == 0]
            backend.m_default_indices = (-1, 0)
            svc = DeviceDiscoveryService(backend=backend)

            assert svc.m_scan_devices().m_is_ok()

            result = svc.m_get_default_input()
            assert result.m_is_err() and result.m_get_code() == StatusCode.NO_DATA
            assert result.m_get_message() == DeviceConstants.MSG_NO_DEFAULT_INPUT
            assert svc.m_build_api_payload()[DeviceJsonKeys.INPUTS] == []
        except Exception:
            raise
        finally:
            pass

    def test_unknown_index_is_not_found(self) -> None:
        """A device index that is not in the list is refused, not guessed."""
        try:
            svc = DeviceDiscoveryService(backend=MockAudioBackendProvider())
            assert svc.m_scan_devices().m_is_ok()

            result = svc.m_find_device_by_index(99)

            assert result.m_is_err() and result.m_get_code() == StatusCode.NOT_FOUND
            assert result.m_get_data() is None
        except Exception:
            raise
        finally:
            pass

    def test_refresh_that_raises_keeps_the_old_list(self, logged_failures: list[str]) -> None:
        """A backend that cannot be restarted reports an error and leaves the devices."""
        try:
            backend = MockAudioBackendProvider()
            svc = DeviceDiscoveryService(backend=backend)
            assert svc.m_scan_devices().m_is_ok()
            before = svc.m_get_cached_devices()
            backend.m_devices = []

            with patch.object(backend, "m_refresh_backend", side_effect=OSError("gone")):
                result = svc.m_restart_backend_and_scan()

            assert result.m_is_err() and "gone" not in result.m_get_message()
            assert any("gone" in line for line in logged_failures)
            assert svc.m_get_cached_devices() == before
        except Exception:
            raise
        finally:
            pass
