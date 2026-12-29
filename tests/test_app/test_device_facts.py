"""The audio device facts the debug log gets from the stored settings."""

from src.app.application_launcher.utils import App_Read_Device_Facts
from src.config import InMemorySettingsRepository, PipelineStateStoreService


class TestDeviceFacts:
    """A real settings store, so a renamed settings key is noticed."""

    def test_device_facts_are_the_chosen_devices_of_the_stored_settings(self) -> None:
        """All eight keys are settings that are stored, and the chosen names arrive."""
        try:
            store = PipelineStateStoreService(repository=InMemorySettingsRepository())
            chosen = {
                "input_device_name": "Studio Mic",
                "master_output_device": "CABLE Input",
                "monitor_device_name": "Headphones",
            }
            assert store.m_update_global_settings(dict(chosen)).m_is_ok()
            stored = store.m_get_state_dict()["global"]
            assert isinstance(stored, dict)
            facts = App_Read_Device_Facts(store)
            expected = {
                "input_device_name",
                "input_device_host_api",
                "master_output_device",
                "monitor_output_target",
                "monitor_device_name",
                "user_virtual_outputs",
                "sample_rate",
                "buffer_size",
            }
            assert set(facts) == expected
            assert expected <= set(stored)
            assert facts == {key: stored[key] for key in expected}
            assert facts | chosen == facts
        except Exception:
            raise
        finally:
            pass
