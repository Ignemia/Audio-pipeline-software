"""A failed microphone lookup is an error, not the present microphone."""

from unittest.mock import MagicMock

from src.audio import AudioEngineConfig, DeviceConstants, DeviceDiscoveryService
from src.config import GlobalUpdateRequest
from src.config.global_settings_apply_service.utils import Config_Resolve_Input_Device
from src.config.present_microphone import PresentMicrophone
from src.dsp_core import StatusCode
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
            request = GlobalUpdateRequest(m_mic_name="Desk mic")
            found = Config_Resolve_Input_Device(
                DeviceDiscoveryService(backend=backend), AudioEngineConfig(), request, present
            ).m_get_data()
            assert found is not None
            assert (found.m_device_index, found.m_host_api) == (1, "Windows DirectSound")
        except Exception:
            raise
        finally:
            pass

    def test_the_index_of_an_output_is_no_microphone(self) -> None:
        """Alone it is refused; beside the name of a headset it does not hide its microphone."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_devices = [
                {"name": "Headset", "hostapi": 1, "max_output_channels": 2},
                {"name": "Headset", "hostapi": 1, "max_input_channels": 1},
            ]
            discovery = DeviceDiscoveryService(backend=backend)
            by_index = GlobalUpdateRequest(m_mic_index=0)
            config = AudioEngineConfig(m_input_device_index=1)
            refused = Config_Resolve_Input_Device(discovery, config, by_index)
            assert refused.m_get_code() == StatusCode.NOT_FOUND
            by_name = GlobalUpdateRequest(m_mic_name="Headset", m_mic_index=0)
            found = Config_Resolve_Input_Device(discovery, config, by_name).m_get_data()
            assert found is not None and found.m_device_index == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_new_microphone_is_not_called_missing_when_nothing_can_be_read(self) -> None:
        """The present one stays; for another one the answer says that the devices are unread."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = []
            discovery = DeviceDiscoveryService(backend=backend)
            present = PresentMicrophone(("Desk mic",))
            asked = [
                Config_Resolve_Input_Device(
                    discovery, AudioEngineConfig(), GlobalUpdateRequest(m_mic_name=name), present
                )
                for name in ("Desk mic", "Headset")
            ]
            assert asked[0].m_is_ok()
            assert asked[1].m_get_message() == DeviceConstants.MSG_NO_DEVICE_RECORDS
        except Exception:
            raise
        finally:
            pass

    def test_failed_lookup_is_an_error(self, logged_failures: list[str]) -> None:
        """A discovery that raises ends in an error result, and its cause is logged."""
        try:
            discovery = MagicMock()
            discovery.m_find_device_by_name.side_effect = RuntimeError("backend gone")
            request = GlobalUpdateRequest(m_mic_name="Desk mic")
            result = Config_Resolve_Input_Device(discovery, AudioEngineConfig(), request)
            assert result.m_is_err() and "backend gone" not in result.m_get_message()
            assert any("backend gone" in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass
