"""A failed microphone lookup is an error, not the present microphone."""

from unittest.mock import MagicMock

from src.api.global_settings_controller.utils import Api_Resolve_Input_Device
from src.api.present_microphone import PresentMicrophone
from src.audio import AudioEngineConfig, DeviceDiscoveryService
from src.config import SettingsJsonKeys
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider


class TestResolveInputDevice:
    """PUT /api/global must not answer success when the lookup crashed."""

    def test_the_saved_sound_system_goes_first(self) -> None:
        """A microphone sent by name alone is the one of the system in the settings."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = [{"name": "MME"}, {"name": "Windows DirectSound"}]
            backend.m_devices = [
                {"name": "Desk mic", "hostapi": system, "max_input_channels": 1}
                for system in (0, 1)
            ]
            present = PresentMicrophone(("Desk mic",), "Windows DirectSound")
            payload: dict[str, object] = {SettingsJsonKeys.INPUT_DEVICE_NAME: "Desk mic"}
            found = Api_Resolve_Input_Device(
                DeviceDiscoveryService(backend=backend), AudioEngineConfig(), payload, present
            ).m_get_data()
            assert found is not None
            assert (found.m_device_index, found.m_host_api) == (1, "Windows DirectSound")
        except Exception:
            raise
        finally:
            pass

    def test_failed_lookup_is_an_error(self) -> None:
        """A discovery that raises ends in an error result that names the cause."""
        try:
            discovery = MagicMock()
            discovery.m_find_device_by_name.side_effect = RuntimeError("backend gone")
            payload: dict[str, object] = {SettingsJsonKeys.INPUT_DEVICE_NAME: "Desk mic"}
            result = Api_Resolve_Input_Device(discovery, AudioEngineConfig(), payload)
            assert result.m_is_err() and "backend gone" in result.m_get_message()
        except Exception:
            raise
        finally:
            pass
