"""PUT /api/global: what a payload asks for, without an engine."""

import pytest

from src.audio import BufferSizePreset
from src.config import GlobalUpdateRequest, SettingsSchemaConstants
from src.dsp_core import NodeConfigMode, StatusCode


class TestGlobalUpdateRequest:
    """Values of no use are refused; what is not sent stays None."""

    @pytest.mark.parametrize(
        ("payload", "message"),
        [
            ({"buffer_size": 100}, SettingsSchemaConstants.MSG_INVALID_BUFFER),
            ({"buffer_size": None}, SettingsSchemaConstants.MSG_INVALID_BUFFER),
            ({"app_mode": "expert"}, SettingsSchemaConstants.MSG_INVALID_APP_MODE),
            (
                {"monitor_enabled": None},
                SettingsSchemaConstants.MSG_FLAG_NOT_BOOL.format(field="monitor_enabled"),
            ),
        ],
    )
    def test_a_bad_value_is_refused(self, payload: dict[str, object], message: str) -> None:
        """The answer names the field, as the page shows it."""
        try:
            parsed = GlobalUpdateRequest.s_Parse(payload)
            assert parsed.m_is_err()
            assert parsed.m_get_code() == StatusCode.INVALID_PARAMETER
            assert parsed.m_get_message() == message
        except Exception:
            raise
        finally:
            pass

    def test_what_is_sent_is_read(self) -> None:
        """Names lose the spaces around them; the whole payload is kept for the store."""
        try:
            payload: dict[str, object] = {
                "buffer_size": 256,
                "app_mode": NodeConfigMode.ADVANCED.value,
                "monitor_enabled": False,
                "input_device_name": " Desk mic ",
                "input_device_index": 3,
                "game_warning": True,
            }
            assert GlobalUpdateRequest.s_Parse(payload).m_get_data() == GlobalUpdateRequest(
                BufferSizePreset.BALANCED, NodeConfigMode.ADVANCED, False, "Desk mic", 3, payload
            )
            assert GlobalUpdateRequest.s_Parse({}).m_get_data() == GlobalUpdateRequest()
        except Exception:
            raise
        finally:
            pass
