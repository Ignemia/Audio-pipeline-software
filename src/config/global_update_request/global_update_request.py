"""What an update of the global settings asks for."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.audio import AudioEngineJsonKeys, BufferSizePreset
from src.common import JsonNumber
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode


@dataclass(frozen=True)
class GlobalUpdateRequest:
    """One parsed update; None, and an empty microphone name, leave the present value.

    m_sent is the whole payload: the settings store reads its other fields itself.
    """

    m_buffer_size: BufferSizePreset | None = None
    m_app_mode: NodeConfigMode | None = None
    m_monitor_enabled: bool | None = None
    m_mic_name: str = ""
    m_mic_index: int | None = None
    m_sent: dict[str, object] = field(default_factory=dict)

    @staticmethod
    def s_Parse(payload: dict[str, object]) -> ServiceResult[GlobalUpdateRequest]:
        """Read a payload; a buffer size, app mode or monitor flag of no use is refused."""
        try:
            keys, texts = SettingsJsonKeys, SettingsSchemaConstants
            buffer_size: BufferSizePreset | None = None
            if keys.BUFFER_ALIAS in payload or keys.BUFFER_SIZE in payload:
                size = NumericClampHelper.s_ParseInt(
                    payload.get(keys.BUFFER_ALIAS, payload.get(keys.BUFFER_SIZE))
                )
                buffer_size = BufferSizePreset.s_FromInt(size) if size is not None else None
                if buffer_size is None:
                    return ServiceResult.s_Err(
                        texts.MSG_INVALID_BUFFER, code=StatusCode.INVALID_PARAMETER
                    )

            app_mode: NodeConfigMode | None = None
            if keys.APP_MODE in payload:
                app_mode = NodeConfigMode.s_TryFromStr(payload[keys.APP_MODE])
                if app_mode is None:
                    return ServiceResult.s_Err(
                        texts.MSG_INVALID_APP_MODE, code=StatusCode.INVALID_PARAMETER
                    )

            monitor_enabled: bool | None = None
            if AudioEngineJsonKeys.MONITOR_ENABLED in payload:
                raw_monitor = payload[AudioEngineJsonKeys.MONITOR_ENABLED]
                if not isinstance(raw_monitor, bool):
                    return ServiceResult.s_Err(
                        texts.MSG_FLAG_NOT_BOOL.format(field=AudioEngineJsonKeys.MONITOR_ENABLED),
                        code=StatusCode.INVALID_PARAMETER,
                    )
                monitor_enabled = raw_monitor

            raw_name = payload.get(keys.MIC_ALIAS) or payload.get(keys.INPUT_DEVICE_NAME)
            return ServiceResult.s_Ok(
                GlobalUpdateRequest(
                    m_buffer_size=buffer_size,
                    m_app_mode=app_mode,
                    m_monitor_enabled=monitor_enabled,
                    m_mic_name=raw_name.strip() if isinstance(raw_name, str) else "",
                    m_mic_index=JsonNumber.s_Int(payload.get(keys.INPUT_DEVICE_INDEX)),
                    m_sent=dict(payload),
                )
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, code=StatusCode.INVALID_PARAMETER
            )
        finally:
            pass
