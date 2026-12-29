"""Loads node settings JSON and applies it to an AudioNode."""

import json
from pathlib import Path

from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.node_settings import NodeSettings
from src.dsp_core import (
    AudioNode,
    NodeConfigMode,
    RemovedSettingsConstants,
    ServiceResult,
    SettingsVersionConstants,
    StatusCode,
)


class NodeSettingsLoader:
    """Reads and validates a settings file for one node id."""

    @staticmethod
    def s_Load(path: Path | None, node_id: str) -> ServiceResult[NodeSettings]:
        """Return ServiceResult[NodeSettings]; None path yields node defaults."""
        try:
            if path is None:
                return ServiceResult.s_Ok(NodeSettings(m_enabled=True, m_mode=None, m_params={}))
            try:
                raw = json.loads(path.read_text(encoding=CliConstants.SETTINGS_ENCODING))
            except (OSError, ValueError) as exc:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_SETTINGS_UNREADABLE}: {exc}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(
                    CliConstants.MSG_SETTINGS_SHAPE, code=StatusCode.INVALID_PARAMETER
                )
            if NodeSettingsLoader.c_IsOldAppFile(raw):
                return ServiceResult.s_Err(
                    CliConstants.MSG_SETTINGS_OLD_VERSION, code=StatusCode.INVALID_PARAMETER
                )
            node_obj = NodeSettingsLoader.c_SelectNodeObject(raw, node_id)
            if node_obj is None:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_SETTINGS_NODE_MISSING}: {node_id}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            parsed = NodeSettingsLoader.c_ParseNodeObject(node_obj)
            settings = parsed.m_get_data()
            if settings is not None:
                for old_name in RemovedSettingsConstants.REMOVED_PARAMS.get(node_id, ()):
                    settings.m_params.pop(old_name, None)
            return parsed
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_IsOldAppFile(raw: dict) -> bool:
        """Return True for a full app file or export of an older version: it needs the app's
        upgrade, which this library does not have. A file without a version is taken as it is.
        """
        try:
            nodes = raw.get(CliConstants.SETTINGS_NODES_KEY)
            if not isinstance(nodes, dict) or CliConstants.SETTINGS_VERSION_KEY not in raw:
                return False
            version = raw[CliConstants.SETTINGS_VERSION_KEY]
            current = SettingsVersionConstants.CURRENT_SCHEMA_VERSION
            return not isinstance(version, int) or version < current
        except Exception:
            return True
        finally:
            pass

    @staticmethod
    def c_SelectNodeObject(raw: dict, node_id: str) -> dict | None:
        """Pick the node object from an app settings.json, or return the file itself."""
        try:
            nodes = raw.get(CliConstants.SETTINGS_NODES_KEY)
            if isinstance(nodes, dict):
                entry = nodes.get(node_id)
                return entry if isinstance(entry, dict) else None
            return raw
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def c_ParseNodeObject(obj: dict) -> ServiceResult[NodeSettings]:
        """Split meta keys from parameters."""
        try:
            switched = obj.get(CliConstants.SETTINGS_ENABLED_KEY)
            bypassed = obj.get(CliConstants.SETTINGS_BYPASSED_KEY)
            flags = (switched, bypassed)
            if any(flag is not None and not isinstance(flag, bool) for flag in flags):
                return ServiceResult.s_Err(  # 0 or "false" must not leave the node running
                    CliConstants.MSG_SETTINGS_INVALID_FLAG, code=StatusCode.INVALID_PARAMETER
                )
            enabled = True
            if switched is not None:
                enabled = switched
            elif bypassed is not None:
                enabled = not bypassed
            mode_text = obj.get(CliConstants.SETTINGS_MODE_KEY)
            mode = NodeConfigMode.s_TryFromStr(mode_text)
            if mode is None and mode_text is not None:
                return ServiceResult.s_Err(
                    CliConstants.MSG_SETTINGS_INVALID_MODE, code=StatusCode.INVALID_PARAMETER
                )
            nested = obj.get(CliConstants.SETTINGS_PARAMS_KEY)
            if isinstance(nested, dict):
                params = {str(key): value for key, value in nested.items()}
            else:
                params = {
                    str(key): value
                    for key, value in obj.items()
                    if key not in CliConstants.SETTINGS_META_KEYS
                }
            return ServiceResult.s_Ok(NodeSettings(m_enabled=enabled, m_mode=mode, m_params=params))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_KnownKeys(param_keys: type) -> set[str]:
        """Collect every string value declared on a ParamKeys class."""
        try:
            return {
                value
                for name, value in vars(param_keys).items()
                if isinstance(value, str) and not name.startswith("_")
            }
        except Exception:
            return set()
        finally:
            pass

    @staticmethod
    def s_ValidateKeys(settings: NodeSettings, param_keys: type) -> ServiceResult[bool]:
        """Reject parameter names the node does not define."""
        try:
            known = NodeSettingsLoader.c_KnownKeys(param_keys)
            unknown = sorted(key for key in settings.m_params if key not in known)
            if unknown:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_SETTINGS_UNKNOWN_KEY}: {', '.join(unknown)}. "
                    f"{CliConstants.MSG_SETTINGS_VALID_KEYS}: {', '.join(sorted(known))}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    @staticmethod
    def s_Apply(node: AudioNode, settings: NodeSettings) -> ServiceResult[bool]:
        """Validate mode, enabled flag, and parameters as a batch, then apply them."""
        try:
            errors: list[str] = []
            for key, value in settings.m_params.items():
                checked = node.m_validate_parameter(key, value)
                if checked.m_is_err():
                    errors.append(f"{key}: {checked.m_get_message()}")
            whole = node.m_validate_parameter_batch(settings.m_params)
            if not errors and whole.m_is_err():
                errors.append(whole.m_get_message())
            if errors:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_SETTINGS_INVALID_PARAM}: " + "; ".join(errors),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            # saved values as they are: a preset or macro goes first, so it replaces none of them
            macros = CliConstants.SETTINGS_MACRO_KEYS
            ordered = sorted(
                settings.m_params.items(),
                key=lambda item: macros.index(item[0]) if item[0] in macros else len(macros),
            )
            applied = node.m_apply_saved_batch(
                dict(ordered),
                enabled=settings.m_enabled,
                mode=settings.m_mode or node.m_get_config_mode(),
            )
            if applied.m_is_err():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_SETTINGS_INVALID_PARAM}: {applied.m_get_message()}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

