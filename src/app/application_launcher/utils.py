"""Helper functions of the application launcher."""

from src.config import PipelineStateStoreService


def App_Read_Device_Facts(state_store: PipelineStateStoreService) -> dict[str, object]:
    """Return the audio device facts of the stored global settings (for the debug log)."""
    try:
        raw = state_store.m_get_state_dict().get("global", {})
        keys = (
            "input_device_name",
            "input_device_host_api",
            "master_output_device",
            "monitor_output_target",
            "monitor_device_name",
            "user_virtual_outputs",
            "sample_rate",
            "buffer_size",
        )
        return {key: raw.get(key) for key in keys} if isinstance(raw, dict) else {}
    except Exception:
        return {}
    finally:
        pass
