"""What a node update payload asks for."""

from dataclasses import dataclass

from src.api.api_response_keys import ApiResponseKeys
from src.api.controller_constants import ControllerConstants
from src.config import GlobalSettingsModel, SettingsJsonKeys, SettingsSchemaConstants
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode


@dataclass(frozen=True)
class NodeUpdateRequest:
    """One parsed node update; None leaves the value of the node as it is."""

    m_enabled: bool | None
    m_mode: NodeConfigMode | None
    m_params: dict[str, object]
    m_active_preset: str | None = None
    m_clear_active_preset: bool = False

    @staticmethod
    def s_Parse(payload: dict[str, object]) -> ServiceResult["NodeUpdateRequest"]:
        """Read a payload; node values stand under 'params' or beside the other keys."""
        try:
            for flag in (
                SettingsJsonKeys.BYPASSED,
                SettingsJsonKeys.ENABLED,
                ApiResponseKeys.PREVIEW,
            ):
                if flag in payload and not isinstance(payload[flag], bool):
                    return ServiceResult.s_Err(
                        ControllerConstants.MSG_FLAG_NOT_BOOL.format(field=flag),
                        code=StatusCode.INVALID_PARAMETER,
                    )
            next_enabled: bool | None = None
            raw_bypassed = payload.get(SettingsJsonKeys.BYPASSED)
            if isinstance(raw_bypassed, bool):
                next_enabled = not raw_bypassed
            raw_enabled = payload.get(SettingsJsonKeys.ENABLED)
            if isinstance(raw_enabled, bool):
                next_enabled = raw_enabled

            parsed_mode: NodeConfigMode | None = None
            if SettingsJsonKeys.MODE in payload:
                parsed_mode = GlobalSettingsModel.s_TryParseMode(payload[SettingsJsonKeys.MODE])
                if parsed_mode is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                    )

            source_map = payload.get(SettingsJsonKeys.PARAMS, payload)
            if not isinstance(source_map, dict):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_PARAMS_OBJ_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            excluded_keys = {
                SettingsJsonKeys.BYPASSED,
                SettingsJsonKeys.ENABLED,
                SettingsJsonKeys.MODE,
                SettingsJsonKeys.ACTIVE_PRESET,
                SettingsJsonKeys.ACTIVE_PRESET_LEGACY,
                ApiResponseKeys.PREVIEW,
            }
            filtered_params: dict[str, object] = {
                str(key): val for key, val in source_map.items() if str(key) not in excluded_keys
            }

            # A preset key with no usable name clears the saved preset.
            preset_map: dict[str, object] = payload
            preset_key = SettingsJsonKeys.ACTIVE_PRESET
            if preset_key not in payload and SettingsJsonKeys.PARAMS in payload:
                preset_map = source_map
                preset_key = SettingsJsonKeys.ACTIVE_PRESET_LEGACY
            raw_preset = preset_map.get(preset_key)
            preset = raw_preset.strip() if isinstance(raw_preset, str) else ""

            return ServiceResult.s_Ok(
                NodeUpdateRequest(
                    m_enabled=next_enabled,
                    m_mode=parsed_mode,
                    m_params=filtered_params,
                    m_active_preset=preset or None,
                    m_clear_active_preset=preset_key in preset_map and not preset,
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Invalid node update payload: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
