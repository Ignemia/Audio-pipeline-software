"""Loads node settings JSON in flat, per-node, or full app settings.json shape and applies it to a
node.
"""

import json
from pathlib import Path

from src.dsp_cli.constants import CliConstants
from src.dsp_cli.models import NodeSettings
from src.dsp_core import AudioNode, NodeConfigMode, ServiceResult, StatusCode


class NodeSettingsLoader:
    """Reads and validates a settings file for one node id."""

    @classmethod
    def load(cls, path: Path | None, node_id: str) -> ServiceResult:
        """Return ServiceResult[NodeSettings]; None path yields node defaults."""
        if path is None:
            return ServiceResult.s_Ok(NodeSettings(enabled=True, mode=None, params={}))
        try:
            raw = json.loads(path.read_text(encoding=CliConstants.ENCODING))
        except (OSError, ValueError) as exc:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_SETTINGS_UNREADABLE}: {exc}", code=StatusCode.INVALID_PARAMETER
            )
        if not isinstance(raw, dict):
            return ServiceResult.s_Err(
                CliConstants.MSG_SETTINGS_SHAPE, code=StatusCode.INVALID_PARAMETER
            )
        node_obj = cls._select_node_object(raw, node_id)
        if node_obj is None:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_SETTINGS_NODE_MISSING}: {node_id}",
                code=StatusCode.INVALID_PARAMETER,
            )
        return cls._parse_node_object(node_obj)

    @classmethod
    def _select_node_object(cls, raw: dict, node_id: str) -> dict | None:
        """Pick the node object from an app settings.json, or return the file itself."""
        nodes = raw.get(CliConstants.SETTINGS_NODES_KEY)
        if isinstance(nodes, dict):
            entry = nodes.get(node_id)
            return entry if isinstance(entry, dict) else None
        return raw

    @classmethod
    def _parse_node_object(cls, obj: dict) -> ServiceResult:
        """Split meta keys from parameters. A 'params' object wins; otherwise non-meta keys are
        parameters.
        """
        enabled = True
        if isinstance(obj.get(CliConstants.SETTINGS_ENABLED_KEY), bool):
            enabled = bool(obj[CliConstants.SETTINGS_ENABLED_KEY])
        elif isinstance(obj.get(CliConstants.SETTINGS_BYPASSED_KEY), bool):
            enabled = not bool(obj[CliConstants.SETTINGS_BYPASSED_KEY])
        mode = obj.get(CliConstants.SETTINGS_MODE_KEY)
        if mode is not None and mode not in (CliConstants.MODE_BASIC, CliConstants.MODE_ADVANCED):
            return ServiceResult.s_Err(
                CliConstants.MSG_SETTINGS_INVALID_MODE, code=StatusCode.INVALID_PARAMETER
            )
        nested = obj.get(CliConstants.SETTINGS_PARAMS_KEY)
        if isinstance(nested, dict):
            params = {str(k): v for k, v in nested.items()}
        else:
            params = {str(k): v for k, v in obj.items() if k not in CliConstants.SETTINGS_META_KEYS}
        return ServiceResult.s_Ok(NodeSettings(enabled=enabled, mode=mode, params=params))

    @classmethod
    def known_keys(cls, param_keys: type) -> set:
        """Collect every string value declared on a ParamKeys class."""
        return {
            value
            for name, value in vars(param_keys).items()
            if isinstance(value, str) and not name.startswith("_")
        }

    @classmethod
    def validate_keys(cls, settings: NodeSettings, param_keys: type) -> ServiceResult:
        """Reject parameter names the node does not define, listing the valid ones."""
        known = cls.known_keys(param_keys)
        unknown = sorted(k for k in settings.params if k not in known)
        if unknown:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_SETTINGS_UNKNOWN_KEY}: {', '.join(unknown)}. "
                f"{CliConstants.MSG_SETTINGS_VALID_KEYS}: {', '.join(sorted(known))}",
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(True)

    @classmethod
    def apply(cls, node: AudioNode, settings: NodeSettings) -> ServiceResult:
        """Apply mode, enabled flag, and each parameter; collect every rejected key."""
        if settings.mode is not None:
            node.m_set_config_mode(NodeConfigMode(settings.mode))
        node.m_set_enabled(settings.enabled)
        errors: list = []
        for key, value in settings.params.items():
            res = node.m_set_parameter(key, value)
            if res.m_is_err():
                errors.append(f"{key}: {res.m_get_message()}")
        if errors:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_SETTINGS_INVALID_PARAM}: " + "; ".join(errors),
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(True)
