"""Helper functions of the application launcher."""

import gc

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


def App_Freeze_Startup_Heap() -> bool:
    """Collect once, then set the start-up objects aside from the garbage collector.

    Later full collections no longer walk them, so they hold up the audio thread for less time.
    The collector's thresholds stay as they are. Only the first call in a process does anything.
    """
    try:
        if gc.get_freeze_count() > 0:
            return False
        gc.collect()
        gc.freeze()
        return True
    except Exception:
        return False
    finally:
        pass
