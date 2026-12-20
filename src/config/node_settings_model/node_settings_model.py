"""Per-node configuration snapshot (enabled/bypassed, local mode, preset, params)."""

from copy import deepcopy

from src.config.global_settings_model import GlobalSettingsModel
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode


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
        """Initialize per-node configuration snapshot."""
        try:
            self.m_node_id: str = node_id
            self.m_enabled: bool = enabled
            self.__m_mode: NodeConfigMode = mode
            self.__m_active_preset: str | None = active_preset
            self.__m_params: dict[str, object] = deepcopy(params) if params is not None else {}
        except Exception as exc:
            raise ValueError("Failed to initialize NodeSettingsModel") from exc
        finally:
            pass

    def m_get_node_id(self) -> str:
        """Return canonical node identifier."""
        try:
            return self.m_node_id
        except Exception:
            return ""
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True if node is active (not bypassed)."""
        try:
            return self.m_enabled
        except Exception:
            return False
        finally:
            pass

    def m_is_bypassed(self) -> bool:
        """Return True if node is bypassed."""
        try:
            return not self.m_enabled
        except Exception:
            return True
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
        except Exception:
            return {}
        finally:
            pass

    def m_clone(self) -> "NodeSettingsModel":
        """Return an independent copy of this NodeSettingsModel."""
        try:
            return NodeSettingsModel(
                node_id=self.m_node_id,
                enabled=self.m_enabled,
                mode=self.__m_mode,
                active_preset=self.__m_active_preset,
                params=self.__m_params,
            )
        except Exception:
            return NodeSettingsModel(node_id=self.m_node_id)
        finally:
            pass

    def m_with_updates(
        self,
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
        params: dict[str, object] | None = None,
        active_preset: str | None = None,
        clear_active_preset: bool = False,
    ) -> "NodeSettingsModel":
        """Return updated NodeSettingsModel merging supplied fields."""
        try:
            next_enabled = self.m_enabled if enabled is None else enabled
            next_mode = self.__m_mode if mode is None else mode
            next_preset: str | None
            if clear_active_preset:
                next_preset = None
            elif active_preset is not None:
                next_preset = active_preset
            else:
                next_preset = self.__m_active_preset
            next_params = deepcopy(self.__m_params)
            if params is not None:
                for param_key, param_value in params.items():
                    key_str = param_key
                    if key_str == SettingsJsonKeys.ACTIVE_PRESET_LEGACY:
                        next_preset = (
                            param_value
                            if isinstance(param_value, str) and param_value.strip()
                            else None
                        )
                        continue
                    if key_str in (
                        SettingsJsonKeys.BYPASSED,
                        SettingsJsonKeys.ENABLED,
                        SettingsJsonKeys.MODE,
                        SettingsJsonKeys.ACTIVE_PRESET,
                    ):
                        continue
                    next_params[key_str] = deepcopy(param_value)
            return NodeSettingsModel(
                node_id=self.m_node_id,
                enabled=next_enabled,
                mode=next_mode,
                active_preset=next_preset,
                params=next_params,
            )
        except Exception:
            return self.m_clone()
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize node settings to canonical JSON dictionary."""
        try:
            return {
                SettingsJsonKeys.ENABLED: self.m_enabled,
                SettingsJsonKeys.BYPASSED: not self.m_enabled,
                SettingsJsonKeys.MODE: self.__m_mode.value,
                SettingsJsonKeys.ACTIVE_PRESET: self.__m_active_preset,
                SettingsJsonKeys.PARAMS: deepcopy(self.__m_params),
            }
        except Exception:
            return {}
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
            seed = base.m_clone() if base is not None else NodeSettingsModel(node_id=node_id)

            next_enabled: bool | None = None
            if isinstance(data.get(SettingsJsonKeys.ENABLED), bool):
                next_enabled = bool(data[SettingsJsonKeys.ENABLED])
            elif isinstance(data.get(SettingsJsonKeys.BYPASSED), bool):
                next_enabled = not bool(data[SettingsJsonKeys.BYPASSED])

            next_mode = GlobalSettingsModel.s_TryParseMode(data.get(SettingsJsonKeys.MODE))

            next_preset: str | None = None
            clear_preset = False
            if SettingsJsonKeys.ACTIVE_PRESET in data:
                raw_p = data[SettingsJsonKeys.ACTIVE_PRESET]
                if isinstance(raw_p, str) and raw_p.strip():
                    next_preset = raw_p.strip()
                else:
                    clear_preset = True

            raw_params = data.get(SettingsJsonKeys.PARAMS)
            parsed_params: dict[str, object] | None = (
                {str(k): v for k, v in raw_params.items()}
                if isinstance(raw_params, dict)
                else None
            )
            return ServiceResult.s_Ok(
                seed.m_with_updates(
                    enabled=next_enabled,
                    mode=next_mode,
                    params=parsed_params,
                    active_preset=next_preset,
                    clear_active_preset=clear_preset,
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
