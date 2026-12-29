"""Per-node configuration snapshot (enabled/bypassed, local mode, preset, params)."""

from copy import deepcopy

from src.config.node_settings_model.enums import PresetChange
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeConfigMode, RemovedSettingsConstants, ServiceResult, StatusCode


class NodeSettingsModel:
    """Per-node configuration snapshot."""

    def __init__(
        self,
        node_id: str,
        enabled: bool = True,
        mode: NodeConfigMode = NodeConfigMode.BASIC,
        active_preset: str | None = None,
        params: dict[str, object] | None = None,
    ) -> None:
        """params is taken over: the caller does not change its values afterwards."""
        try:
            self.__m_node_id: str = node_id
            self.__m_enabled: bool = enabled
            self.__m_mode: NodeConfigMode = mode
            self.__m_active_preset: str | None = active_preset
            self.__m_params: dict[str, object] = dict(params) if params is not None else {}
        except Exception as exc:
            raise ValueError("Failed to initialize NodeSettingsModel") from exc
        finally:
            pass

    def m_get_node_id(self) -> str:
        """Return canonical node identifier."""
        try:
            return self.__m_node_id
        except Exception:
            return ""
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True if node is active (not bypassed)."""
        try:
            return self.__m_enabled
        except Exception:
            return False
        finally:
            pass

    def m_get_mode(self) -> NodeConfigMode:
        """Return node configuration mode (BASIC or ADVANCED)."""
        try:
            return self.__m_mode
        except Exception:
            return NodeConfigMode.BASIC
        finally:
            pass

    def m_get_active_preset(self) -> str | None:
        """Return active per-node preset key or None."""
        try:
            return self.__m_active_preset
        except Exception:
            return None
        finally:
            pass

    def m_get_params(self) -> dict[str, object]:
        """Return deep copy of node parameter dictionary."""
        try:
            return deepcopy(self.__m_params)
        except Exception as exc:
            raise RuntimeError("Failed to copy the node parameters") from exc
        finally:
            pass

    def m_with_updates(
        self,
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
        params: dict[str, object] | None = None,
        active_preset: str | None | PresetChange = PresetChange.KEEP,
    ) -> "NodeSettingsModel":
        """Return updated NodeSettingsModel merging supplied fields; a preset of None clears."""
        try:
            next_enabled = self.__m_enabled if enabled is None else enabled
            next_mode = self.__m_mode if mode is None else mode
            next_preset: str | None = (
                self.__m_active_preset if active_preset is PresetChange.KEEP else active_preset
            )
            next_params = dict(self.__m_params)
            if params is not None:
                for key_str, param_value in params.items():
                    if key_str in (
                        SettingsJsonKeys.ACTIVE_PRESET_LEGACY,
                        SettingsJsonKeys.BYPASSED,
                        SettingsJsonKeys.ENABLED,
                        SettingsJsonKeys.MODE,
                        SettingsJsonKeys.ACTIVE_PRESET,
                    ):
                        continue
                    next_params[key_str] = deepcopy(param_value)
            return NodeSettingsModel(
                node_id=self.__m_node_id,
                enabled=next_enabled,
                mode=next_mode,
                active_preset=next_preset,
                params=next_params,
            )
        except Exception as exc:
            raise RuntimeError("Failed to change the node settings") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize node settings to canonical JSON dictionary."""
        try:
            return {
                SettingsJsonKeys.ENABLED: self.__m_enabled,
                SettingsJsonKeys.BYPASSED: not self.__m_enabled,
                SettingsJsonKeys.MODE: self.__m_mode.value,
                SettingsJsonKeys.ACTIVE_PRESET: self.__m_active_preset,
                SettingsJsonKeys.PARAMS: deepcopy(self.__m_params),
            }
        except Exception as exc:
            raise RuntimeError("Failed to serialize the node settings") from exc
        finally:
            pass

    @staticmethod
    def s_NameAsToday(node_id: str, entry: dict[str, object]) -> dict[str, object]:
        """Return the saved entry of a node with the present names in place of old ones.

        Old files keep the preset among the parameters; there it wins over the field.
        """
        try:
            raw_params = entry.get(SettingsJsonKeys.PARAMS)
            if not isinstance(raw_params, dict):
                return entry
            params: dict[str, object] = {str(key): value for key, value in raw_params.items()}
            renamed = SettingsSchemaConstants.LEGACY_PARAM_NAMES.get(node_id, {})
            for old_name in [name for name in params if name in renamed]:
                params[renamed[old_name]] = params.pop(old_name)
            named = {**entry, SettingsJsonKeys.PARAMS: params}
            if SettingsJsonKeys.ACTIVE_PRESET_LEGACY in params:
                preset = params.pop(SettingsJsonKeys.ACTIVE_PRESET_LEGACY)
                named[SettingsJsonKeys.ACTIVE_PRESET] = preset
            return named
        except Exception as exc:
            raise ValueError(f"Failed to rename the old keys of node '{node_id}'") from exc
        finally:
            pass

    @staticmethod
    def s_FromDict(
        node_id: str,
        data: object,
        base: "NodeSettingsModel | None" = None,
    ) -> ServiceResult["NodeSettingsModel"]:
        """Parse NodeSettingsModel from JSON dict, optionally merging over a default base."""
        try:
            if not isinstance(data, dict):
                return ServiceResult.s_Err(
                    f"{SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY}: '{node_id}'",
                    code=StatusCode.INVALID_PARAMETER,
                )
            data = NodeSettingsModel.s_NameAsToday(node_id, data)
            seed = base if base is not None else NodeSettingsModel(node_id=node_id)

            next_enabled: bool | None = None
            if isinstance(data.get(SettingsJsonKeys.ENABLED), bool):
                next_enabled = bool(data[SettingsJsonKeys.ENABLED])
            elif isinstance(data.get(SettingsJsonKeys.BYPASSED), bool):
                next_enabled = not bool(data[SettingsJsonKeys.BYPASSED])

            next_mode = NodeConfigMode.s_TryFromStr(data.get(SettingsJsonKeys.MODE))

            next_preset: str | None | PresetChange = PresetChange.KEEP
            if SettingsJsonKeys.ACTIVE_PRESET in data:
                raw_preset = data[SettingsJsonKeys.ACTIVE_PRESET]
                named = isinstance(raw_preset, str) and raw_preset.strip()
                next_preset = raw_preset.strip() if named else None

            raw_params = data.get(SettingsJsonKeys.PARAMS)
            parsed_params: dict[str, object] | None = (
                dict(raw_params) if isinstance(raw_params, dict) else None
            )
            if parsed_params is not None:
                for old_name in RemovedSettingsConstants.REMOVED_PARAMS.get(node_id, ()):
                    parsed_params.pop(old_name, None)
            return ServiceResult.s_Ok(
                seed.m_with_updates(
                    enabled=next_enabled,
                    mode=next_mode,
                    params=parsed_params,
                    active_preset=next_preset,
                )
            )
        except Exception as exc:
            return LoggedFailure.s_Answer(
                SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    @staticmethod
    def s_FindRefused(node_id: str, data: object) -> list[str]:
        """Return a message for every field of data that s_FromDict leaves at its old value."""
        try:
            if not isinstance(data, dict):
                return [f"{SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY}: '{node_id}'"]
            keys = SettingsJsonKeys
            preset = data.get(keys.ACTIVE_PRESET)
            usable = {
                keys.ENABLED: isinstance(data.get(keys.ENABLED), bool),
                keys.BYPASSED: isinstance(data.get(keys.BYPASSED), bool),
                keys.MODE: NodeConfigMode.s_TryFromStr(data.get(keys.MODE)) is not None,
                keys.ACTIVE_PRESET: preset is None or isinstance(preset, str),
                keys.PARAMS: isinstance(data.get(keys.PARAMS), dict),
            }
            return [
                SettingsSchemaConstants.MSG_INVALID_NODE_KEY.format(key=key, node=node_id)
                for key, is_usable in usable.items()
                if key in data and not is_usable
            ]
        except Exception as exc:
            raise RuntimeError("Failed to check the fields of a node") from exc
        finally:
            pass
