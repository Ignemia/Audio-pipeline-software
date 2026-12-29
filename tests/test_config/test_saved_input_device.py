"""Which microphone a saved name and audio system resolve to."""

import pytest

from src.audio import DeviceDiscoveryService
from src.config import GlobalSettingsModel, StateStoreConstants
from src.config.saved_input_device_resolver import SavedInputDeviceResolver
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider

NAME = "Shure MV7"


class TestSavedInputDevice:
    """A scripted backend; no audio device is opened."""

    @pytest.mark.parametrize(
        ("saved_api", "index"),
        [("MME", 0), ("Windows DirectSound", 1), ("Core Audio", 0), ("", 0)],
    )
    def test_the_audio_system_picks_between_two_microphones_of_one_name(
        self, saved_api: str, index: int
    ) -> None:
        """The saved system wins; an unknown or unsaved one takes the first of that name."""
        try:
            backend = MockAudioBackendProvider()
            # Without WASAPI the devices of every audio system are listed.
            backend.m_host_apis = [{"name": "MME"}, {"name": "Windows DirectSound"}]
            backend.m_devices = [
                {"name": NAME, "hostapi": host_api, "max_input_channels": 1}
                for host_api in (0, 1)
            ]
            saved = GlobalSettingsModel(input_device_name=NAME, input_device_host_api=saved_api)

            devices = DeviceDiscoveryService(backend=backend)
            assert devices.m_scan_devices().m_is_ok()
            found = SavedInputDeviceResolver(devices).m_resolve(saved)

            assert found.m_index == index
            assert found.m_warning is None
        except Exception:
            raise
        finally:
            pass

    def test_a_name_saved_under_a_hidden_audio_system_finds_the_listed_one(self) -> None:
        """With WASAPI present, a microphone saved under MME is the WASAPI one of that name."""
        try:
            saved = GlobalSettingsModel(input_device_name=NAME, input_device_host_api="MME")

            devices = DeviceDiscoveryService(backend=MockAudioBackendProvider())
            assert devices.m_scan_devices().m_is_ok()
            found = SavedInputDeviceResolver(devices).m_resolve(saved)

            assert found.m_index == 1
            assert found.m_warning is None
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("saved_name", "saved_index"), [(NAME, 0), ("", 0), ("", None)])
    def test_no_microphone_at_all_resolves_to_none(
        self, saved_name: str, saved_index: int | None
    ) -> None:
        """Only a saved choice, by name or by number, is reported as missing."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_devices = []
            saved = GlobalSettingsModel(
                input_device_name=saved_name, input_device_index=saved_index
            )

            devices = DeviceDiscoveryService(backend=backend)
            assert devices.m_scan_devices().m_is_ok()
            found = SavedInputDeviceResolver(devices).m_resolve(saved)

            assert found.m_index is None and not found.m_failed
            assert found.m_sample_rate == saved.m_get_sample_rate()
            warning = found.m_warning
            if saved_name or saved_index is not None:
                assert warning is not None
                assert warning.startswith(StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX)
            else:
                assert warning is None
        except Exception:
            raise
        finally:
            pass
