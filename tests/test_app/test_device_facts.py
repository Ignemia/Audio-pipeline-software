"""The audio device facts the debug log gets from the stored settings."""

from src.config import InMemorySettingsRepository, PipelineStateStoreService, SettingsDocumentEditor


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
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, dict(chosen))
            ).m_is_ok()
            stored = store.m_get_state_dict()["global"]
            assert isinstance(stored, dict)
            facts = store.m_get_document_snapshot().m_get_global_settings().m_get_device_facts()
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
