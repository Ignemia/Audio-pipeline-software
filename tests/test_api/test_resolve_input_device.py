"""A failed microphone lookup is an error, not the present microphone."""

from unittest.mock import MagicMock

from src.api.engine_control_controller.utils import Api_Resolve_Input_Device
from src.audio import AudioEngineConfig
from src.config import SettingsJsonKeys


class TestResolveInputDevice:
    """PUT /api/global must not answer success when the lookup crashed."""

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
