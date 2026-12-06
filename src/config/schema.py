"""Versioned settings schema, defaults factory, clamping helpers, and migration."""

import math
from copy import deepcopy
from datetime import datetime, timezone
from enum import Enum
from typing import ClassVar

from src import AppMetadata
from src.api.graph_edge_parser import GraphEdgeParser, NodeIdNormalizer
from src.audio.engine import BufferSizePreset
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds, ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge


class SettingsSchemaConstants:
    """Centralized schema versions, filenames, bounds, defaults, and diagnostic messages."""

    CURRENT_SCHEMA_VERSION: int = 4
    MIN_SCHEMA_VERSION: int = 0
    SCHEMA_V0: int = 0
    SCHEMA_V1: int = 1
    SCHEMA_V2: int = 2
    SCHEMA_V3: int = 3
    PARAM_MATCH_TOLERANCE: float = 1e-3
    COMP_NODE_ID: str = NodeIds.COMP
    LIMITER_NODE_ID: str = NodeIds.LIMITER
    GATE_NODE_ID: str = NodeIds.GATE
    GATE_DOM_ID: str = "node-gate"
    AEC_DOM_ID: str = "node-aec"
    V2_GATE_DEFAULT_X: float = 260.0
    V2_GATE_DEFAULT_Y: float = 70.0
    V2_AEC_DEFAULT_X: float = 480.0
    V2_AEC_DEFAULT_Y: float = 70.0
    COORD_ROUND_DIGITS: int = 2
    APP_DIR_NAME: str = "ResonantAudio"
    SETTINGS_FILENAME: str = "settings.json"
    BACKUP_SUFFIX: str = ".bak"
    TEMP_SUFFIX: str = ".tmp"
    CORRUPT_SUFFIX_PREFIX: str = ".corrupt."
    ENV_CONFIG_DIR: str = "RESONANT_AUDIO_CONFIG_DIR"
    MAX_SETTINGS_FILE_BYTES: int = 2_097_152
    JSON_INDENT: int = 2
    AUTOSAVE_DEBOUNCE_SEC: float = 0.25

    MIN_WINDOW_WIDTH: int = 720
    MAX_WINDOW_WIDTH: int = 1600
    DEFAULT_WINDOW_WIDTH: int = 1200
    MIN_WINDOW_HEIGHT: int = 480
    MAX_WINDOW_HEIGHT: int = 900
    DEFAULT_WINDOW_HEIGHT: int = 800

    MIN_NODE_POS_COORD: float = 0.0
    MAX_NODE_POS_COORD: float = 10000.0

    DEFAULT_INPUT_DEVICE_NAME: str = ""
    DEFAULT_INPUT_HOST_API: str = "Windows WASAPI"
    DEFAULT_MONITOR_DEVICE_NAME: str = "Browser Page Output (OS Default)"

    DOM_PREFIX: str = "node-"
    ANCHOR_UNDERSCORE: str = "_"
    ANCHOR_HYPHEN: str = "-"

    MSG_INVALID_SCHEMA_VERSION: str = "Invalid settings schema_version"
    MSG_FUTURE_SCHEMA_VERSION: str = (
        "Settings file was created by a newer ResonantAudio schema version"
    )
    MSG_INVALID_ROOT: str = "Settings payload root must be a JSON object"
    MSG_INVALID_BUFFER: str = "Unsupported buffer size; expected 64, 128, or 256"
    MSG_INVALID_SAMPLE_RATE: str = "Sample rate outside supported DSP bounds"
    MSG_INVALID_APP_MODE: str = "Unsupported app_mode; expected 'basic' or 'adv'"
    MSG_INVALID_HARDWARE_TIER: str = "Unsupported hardware_tier; expected budget, mid, or high"
    MSG_INVALID_OVERARCHING: str = "Unsupported active_overarching preset identifier"
    MSG_INVALID_DEVICE_INDEX: str = "Invalid 'input_device_index'"
    MSG_INVALID_POSITION_ENTRY: str = "Node position entry must be an object"
    MSG_INVALID_POSITION_COORDS: str = "Node position requires finite numeric 'x' and 'y' values"
    MSG_INVALID_UI_PAYLOAD: str = "UI window payload must be an object"
    MSG_INVALID_UI_DIMENSIONS: str = "UI window width/height must be finite integers"
    MSG_INVALID_GLOBAL_SECTION: str = "Global settings section must be an object"
    MSG_INVALID_NODES_SECTION: str = "Nodes settings section must be an object"
    MSG_INVALID_GRAPH_SECTION: str = "Graph settings section must be an object"
    MSG_INVALID_LAYOUT_SECTION: str = "Layout settings section must be an object"
    MSG_INVALID_NODE_ENTRY: str = "Node settings entry must be an object"
    MSG_INVALID_ACTIVE_NODES: str = "Field 'active_nodes' must be a list of node IDs"
    MSG_INVALID_EDGES_LIST: str = "Field 'edges' must be a list of edge objects"
    MSG_INVALID_AUDITION_SECTION: str = "Field 'audition' must be an object"
    MSG_NODE_NOT_FOUND: str = "Settings node entry not found"
    MSG_MIGRATED_OK: str = "Settings schema migrated cleanly"
    MSG_DOCUMENT_PARSED: str = "Settings document parsed cleanly"


class SettingsJsonKeys:
    """Canonical JSON dictionary keys preventing inline string literals."""

    SCHEMA_VERSION: str = "schema_version"
    APP_VERSION: str = "app_version"
    SAVED_AT_ISO: str = "saved_at_iso"
    GLOBAL: str = "global"
    NODES: str = "nodes"
    GRAPH: str = "graph"
    LAYOUT: str = "layout"
    UI: str = "ui"

    APP_MODE: str = "app_mode"
    ACTIVE_OVERARCHING: str = "active_overarching"
    HARDWARE_TIER: str = "hardware_tier"
    INPUT_DEVICE_NAME: str = "input_device_name"
    INPUT_DEVICE_HOST_API: str = "input_device_host_api"
    INPUT_DEVICE_INDEX: str = "input_device_index"
    MONITOR_DEVICE_NAME: str = "monitor_device_name"
    BUFFER_SIZE: str = "buffer_size"
    SAMPLE_RATE: str = "sample_rate"

    MIC_ALIAS: str = "mic"
    PHONES_ALIAS: str = "phones"
    BUFFER_ALIAS: str = "buffer"

    ENABLED: str = "enabled"
    BYPASSED: str = "bypassed"
    MODE: str = "mode"
    ACTIVE_PRESET: str = "active_preset"
    ACTIVE_PRESET_LEGACY: str = "_activePreset"
    PARAMS: str = "params"

    ACTIVE_NODES: str = "active_nodes"
    EDGES: str = "edges"
    AUDITION: str = "audition"
    SELECTED_NODE_IDS: str = "selected_node_ids"

    NODE_POSITIONS: str = "node_positions"
    X: str = "x"
    Y: str = "y"

    WINDOW_WIDTH: str = "window_width"
    WINDOW_HEIGHT: str = "window_height"
    WIDTH_ALIAS: str = "width"
    HEIGHT_ALIAS: str = "height"


class HardwareTier(Enum):
    """Hardware tier presets controlling AI denoise recommendations."""

    BUDGET = "budget"
    MID = "mid"
    HIGH = "high"

    @classmethod
    def try_from_str(cls, raw: object) -> "HardwareTier | None":
        """Parse raw string into HardwareTier, returning None if unrecognized."""
        if isinstance(raw, str):
            norm = raw.strip().lower()
            for member in cls:
                if member.value == norm:
                    return member
        return None

    @classmethod
    def from_str(cls, raw: object) -> "HardwareTier":
        """Normalize raw string into a valid HardwareTier, defaulting to HIGH."""
        parsed = cls.try_from_str(raw)
        return parsed if parsed is not None else cls.HIGH


class OverarchingPresetId(Enum):
    """Pipeline-wide overarching vocal preset identifiers matching mockup.js."""

    CLOSE_BALANCED = "close_balanced"
    CLOSE_NOISY = "close_noisy"
    CLOSE_CONSTRUCTION = "close_construction"
    FAR_QUIET = "far_quiet"
    FAR_NOISY = "far_noisy"
    BROADCAST_PRO = "broadcast_pro"
    CUSTOM = "custom"

    @classmethod
    def try_from_str(cls, raw: object) -> "OverarchingPresetId | None":
        """Parse raw string into OverarchingPresetId, returning None if unrecognized."""
        if isinstance(raw, str):
            norm = raw.strip().lower()
            for member in cls:
                if member.value == norm:
                    return member
        return None

    @classmethod
    def from_str(cls, raw: object) -> "OverarchingPresetId":
        """Normalize raw string into OverarchingPresetId, defaulting to CLOSE_BALANCED."""
        parsed = cls.try_from_str(raw)
        return parsed if parsed is not None else cls.CLOSE_BALANCED


class NumericClampHelper:
    """Safe finite numeric parsing and clamping helpers guarding against bool/NaN/Inf."""

    @classmethod
    def parse_int(cls, value: object) -> int | None:
        """Parse finite integer or numeric string cleanly, rejecting bool/NaN/Inf."""
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            if not math.isfinite(value):
                return None
            return round(value)
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            try:
                parsed = float(stripped)
            except ValueError:
                return None
            if not math.isfinite(parsed):
                return None
            return round(parsed)
        return None

    @classmethod
    def parse_float(cls, value: object) -> float | None:
        """Parse finite float or numeric string cleanly, rejecting bool/NaN/Inf."""
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)):
            as_float = float(value)
            return as_float if math.isfinite(as_float) else None
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            try:
                as_float = float(stripped)
            except ValueError:
                return None
            return as_float if math.isfinite(as_float) else None
        return None

    @classmethod
    def clamp_int(cls, value: int, minimum: int, maximum: int) -> int:
        """Clamp integer into inclusive [minimum, maximum]."""
        return max(minimum, min(maximum, value))

    @classmethod
    def clamp_float(cls, value: float, minimum: float, maximum: float) -> float:
        """Clamp finite float into inclusive [minimum, maximum], falling back to minimum."""
        if not math.isfinite(value):
            return minimum
        return max(minimum, min(maximum, value))


class NodePosition2D:
    """Immutable clamped 2D coordinate for a node card on the browser canvas."""

    def __init__(self, x: float, y: float) -> None:
        self._x: float = NumericClampHelper.clamp_float(
            float(x),
            SettingsSchemaConstants.MIN_NODE_POS_COORD,
            SettingsSchemaConstants.MAX_NODE_POS_COORD,
        )
        self._y: float = NumericClampHelper.clamp_float(
            float(y),
            SettingsSchemaConstants.MIN_NODE_POS_COORD,
            SettingsSchemaConstants.MAX_NODE_POS_COORD,
        )

    def get_x(self) -> float:
        """Return clamped horizontal coordinate."""
        return self._x

    def get_y(self) -> float:
        """Return clamped vertical coordinate."""
        return self._y

    def to_dict(self) -> dict[str, float]:
        """Serialize coordinate to JSON dictionary."""
        return {
            SettingsJsonKeys.X: round(self._x, SettingsSchemaConstants.COORD_ROUND_DIGITS),
            SettingsJsonKeys.Y: round(self._y, SettingsSchemaConstants.COORD_ROUND_DIGITS),
        }

    @classmethod
    def from_dict(cls, data: object) -> ServiceResult["NodePosition2D"]:
        """Parse and clamp a 2D coordinate dictionary."""
        if not isinstance(data, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY,
                code=StatusCode.INVALID_PARAMETER,
            )
        parsed_x = NumericClampHelper.parse_float(data.get(SettingsJsonKeys.X))
        parsed_y = NumericClampHelper.parse_float(data.get(SettingsJsonKeys.Y))
        if parsed_x is None or parsed_y is None:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_POSITION_COORDS,
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(cls(x=parsed_x, y=parsed_y))


class UiWindowSettings:
    """Immutable validated desktop window bounds matching WIN_BOUNDS in mockup.js."""

    def __init__(
        self,
        window_width: int = SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH,
        window_height: int = SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT,
    ) -> None:
        self._window_width: int = NumericClampHelper.clamp_int(
            window_width,
            SettingsSchemaConstants.MIN_WINDOW_WIDTH,
            SettingsSchemaConstants.MAX_WINDOW_WIDTH,
        )
        self._window_height: int = NumericClampHelper.clamp_int(
            window_height,
            SettingsSchemaConstants.MIN_WINDOW_HEIGHT,
            SettingsSchemaConstants.MAX_WINDOW_HEIGHT,
        )

    def get_width(self) -> int:
        """Return clamped window width in pixels."""
        return self._window_width

    def get_height(self) -> int:
        """Return clamped window height in pixels."""
        return self._window_height

    def to_dict(self) -> dict[str, int]:
        """Serialize UI window dimensions."""
        return {
            SettingsJsonKeys.WINDOW_WIDTH: self._window_width,
            SettingsJsonKeys.WINDOW_HEIGHT: self._window_height,
        }

    @classmethod
    def from_dict(cls, data: object) -> ServiceResult["UiWindowSettings"]:
        """Parse and clamp UI window dimensions, accepting canonical or alias keys."""
        if not isinstance(data, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_UI_PAYLOAD,
                code=StatusCode.INVALID_PARAMETER,
            )
        raw_w = (
            data[SettingsJsonKeys.WINDOW_WIDTH]
            if SettingsJsonKeys.WINDOW_WIDTH in data
            else data.get(SettingsJsonKeys.WIDTH_ALIAS)
        )
        raw_h = (
            data[SettingsJsonKeys.WINDOW_HEIGHT]
            if SettingsJsonKeys.WINDOW_HEIGHT in data
            else data.get(SettingsJsonKeys.HEIGHT_ALIAS)
        )

        parsed_w = NumericClampHelper.parse_int(raw_w)
        parsed_h = NumericClampHelper.parse_int(raw_h)
        if (raw_w is not None and parsed_w is None) or (raw_h is not None and parsed_h is None):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_UI_DIMENSIONS,
                code=StatusCode.INVALID_PARAMETER,
            )

        width = parsed_w if parsed_w is not None else SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH
        height = parsed_h if parsed_h is not None else SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT
        return ServiceResult.s_Ok(cls(window_width=width, window_height=height))


class GlobalSettingsModel:
    """Validated global workstation settings snapshot."""

    def __init__(
        self,
        app_mode: NodeConfigMode = NodeConfigMode.BASIC,
        active_overarching: OverarchingPresetId = OverarchingPresetId.CLOSE_BALANCED,
        hardware_tier: HardwareTier = HardwareTier.HIGH,
        input_device_name: str = SettingsSchemaConstants.DEFAULT_INPUT_DEVICE_NAME,
        input_device_host_api: str = SettingsSchemaConstants.DEFAULT_INPUT_HOST_API,
        input_device_index: int | None = None,
        monitor_device_name: str = SettingsSchemaConstants.DEFAULT_MONITOR_DEVICE_NAME,
        buffer_size: BufferSizePreset = BufferSizePreset.BALANCED,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
    ) -> None:
        self._app_mode: NodeConfigMode = app_mode
        self._active_overarching: OverarchingPresetId = active_overarching
        self._hardware_tier: HardwareTier = hardware_tier
        self._input_device_name: str = input_device_name
        self._input_device_host_api: str = input_device_host_api
        self._input_device_index: int | None = input_device_index
        self._monitor_device_name: str = monitor_device_name
        self._buffer_size: BufferSizePreset = buffer_size
        self.m_sample_rate: int = sample_rate

    def get_app_mode(self) -> NodeConfigMode:
        """Return primary workstation config mode (BASIC or ADVANCED)."""
        return self._app_mode

    def get_active_overarching(self) -> OverarchingPresetId:
        """Return active overarching pipeline preset identifier."""
        return self._active_overarching

    def get_hardware_tier(self) -> HardwareTier:
        """Return active PC hardware tier policy."""
        return self._hardware_tier

    def get_input_device_name(self) -> str:
        """Return saved hardware microphone name."""
        return self._input_device_name

    def get_input_device_host_api(self) -> str:
        """Return saved host API name (e.g. Windows WASAPI)."""
        return self._input_device_host_api

    def get_input_device_index(self) -> int | None:
        """Return last known hardware device index or None."""
        return self._input_device_index

    def get_monitor_device_name(self) -> str:
        """Return saved monitor output target label."""
        return self._monitor_device_name

    def get_buffer_size(self) -> BufferSizePreset:
        """Return configured block buffer size preset."""
        return self._buffer_size

    def get_sample_rate(self) -> int:
        """Return configured internal DSP sample rate in Hz."""
        return self.m_sample_rate

    def clone(self) -> "GlobalSettingsModel":
        """Return an independent copy of this GlobalSettingsModel."""
        return GlobalSettingsModel(
            app_mode=self._app_mode,
            active_overarching=self._active_overarching,
            hardware_tier=self._hardware_tier,
            input_device_name=self._input_device_name,
            input_device_host_api=self._input_device_host_api,
            input_device_index=self._input_device_index,
            monitor_device_name=self._monitor_device_name,
            buffer_size=self._buffer_size,
            sample_rate=self.m_sample_rate,
        )

    @classmethod
    def try_parse_mode(cls, raw: object) -> NodeConfigMode | None:
        """Parse 'basic' or 'adv' strictly, returning None if unrecognized."""
        if isinstance(raw, str):
            norm = raw.strip().lower()
            if norm == NodeConfigMode.ADVANCED.value:
                return NodeConfigMode.ADVANCED
            if norm == NodeConfigMode.BASIC.value:
                return NodeConfigMode.BASIC
        return None

    def with_updates(self, patch: dict[str, object]) -> ServiceResult["GlobalSettingsModel"]:
        """Return a new strictly validated GlobalSettingsModel with patch fields applied."""
        next_mode = self._app_mode
        if SettingsJsonKeys.APP_MODE in patch:
            parsed_mode = self.try_parse_mode(patch[SettingsJsonKeys.APP_MODE])
            if parsed_mode is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                )
            next_mode = parsed_mode

        next_preset = self._active_overarching
        if SettingsJsonKeys.ACTIVE_OVERARCHING in patch:
            parsed_preset = OverarchingPresetId.try_from_str(
                patch[SettingsJsonKeys.ACTIVE_OVERARCHING]
            )
            if parsed_preset is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_OVERARCHING,
                    code=StatusCode.INVALID_PARAMETER,
                )
            next_preset = parsed_preset

        next_tier = self._hardware_tier
        if SettingsJsonKeys.HARDWARE_TIER in patch:
            parsed_tier = HardwareTier.try_from_str(patch[SettingsJsonKeys.HARDWARE_TIER])
            if parsed_tier is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_HARDWARE_TIER,
                    code=StatusCode.INVALID_PARAMETER,
                )
            next_tier = parsed_tier

        next_dev_name = self._input_device_name
        if SettingsJsonKeys.INPUT_DEVICE_NAME in patch and isinstance(
            patch[SettingsJsonKeys.INPUT_DEVICE_NAME], str
        ):
            next_dev_name = str(patch[SettingsJsonKeys.INPUT_DEVICE_NAME]).strip()
        elif SettingsJsonKeys.MIC_ALIAS in patch and isinstance(
            patch[SettingsJsonKeys.MIC_ALIAS], str
        ):
            next_dev_name = str(patch[SettingsJsonKeys.MIC_ALIAS]).strip()

        next_host_api = self._input_device_host_api
        if SettingsJsonKeys.INPUT_DEVICE_HOST_API in patch and isinstance(
            patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API], str
        ):
            raw_api = str(patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API]).strip()
            if raw_api:
                next_host_api = raw_api

        next_dev_idx = self._input_device_index
        if SettingsJsonKeys.INPUT_DEVICE_INDEX in patch:
            raw_idx = patch[SettingsJsonKeys.INPUT_DEVICE_INDEX]
            if raw_idx is None:
                next_dev_idx = None
            else:
                parsed_idx = NumericClampHelper.parse_int(raw_idx)
                if parsed_idx is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_DEVICE_INDEX,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                next_dev_idx = parsed_idx

        next_monitor = self._monitor_device_name
        if SettingsJsonKeys.MONITOR_DEVICE_NAME in patch and isinstance(
            patch[SettingsJsonKeys.MONITOR_DEVICE_NAME], str
        ):
            next_monitor = str(patch[SettingsJsonKeys.MONITOR_DEVICE_NAME]).strip()
        elif SettingsJsonKeys.PHONES_ALIAS in patch and isinstance(
            patch[SettingsJsonKeys.PHONES_ALIAS], str
        ):
            next_monitor = str(patch[SettingsJsonKeys.PHONES_ALIAS]).strip()

        next_buf = self._buffer_size
        has_buf_key = (
            SettingsJsonKeys.BUFFER_SIZE in patch or SettingsJsonKeys.BUFFER_ALIAS in patch
        )
        if has_buf_key:
            raw_buf = (
                patch[SettingsJsonKeys.BUFFER_SIZE]
                if SettingsJsonKeys.BUFFER_SIZE in patch
                else patch[SettingsJsonKeys.BUFFER_ALIAS]
            )
            parsed_buf = NumericClampHelper.parse_int(raw_buf)
            preset_buf = BufferSizePreset.from_int(parsed_buf) if parsed_buf is not None else None
            if preset_buf is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_BUFFER,
                    code=StatusCode.INVALID_PARAMETER,
                )
            next_buf = preset_buf

        next_rate = self.m_sample_rate
        if SettingsJsonKeys.SAMPLE_RATE in patch:
            parsed_rate = NumericClampHelper.parse_int(patch[SettingsJsonKeys.SAMPLE_RATE])
            if (
                parsed_rate is None
                or parsed_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or parsed_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_SAMPLE_RATE,
                    code=StatusCode.INVALID_PARAMETER,
                )
            next_rate = parsed_rate

        return ServiceResult.s_Ok(
            GlobalSettingsModel(
                app_mode=next_mode,
                active_overarching=next_preset,
                hardware_tier=next_tier,
                input_device_name=next_dev_name,
                input_device_host_api=next_host_api,
                input_device_index=next_dev_idx,
                monitor_device_name=next_monitor,
                buffer_size=next_buf,
                sample_rate=next_rate,
            )
        )

    def to_dict(self) -> dict[str, object]:
        """Serialize global settings to canonical JSON dictionary."""
        return {
            SettingsJsonKeys.APP_MODE: self._app_mode.value,
            SettingsJsonKeys.ACTIVE_OVERARCHING: self._active_overarching.value,
            SettingsJsonKeys.HARDWARE_TIER: self._hardware_tier.value,
            SettingsJsonKeys.INPUT_DEVICE_NAME: self._input_device_name,
            SettingsJsonKeys.INPUT_DEVICE_HOST_API: self._input_device_host_api,
            SettingsJsonKeys.INPUT_DEVICE_INDEX: self._input_device_index,
            SettingsJsonKeys.MONITOR_DEVICE_NAME: self._monitor_device_name,
            SettingsJsonKeys.BUFFER_SIZE: self._buffer_size.value,
            SettingsJsonKeys.SAMPLE_RATE: self.m_sample_rate,
        }

    @classmethod
    def from_dict(cls, data: object) -> ServiceResult["GlobalSettingsModel"]:
        """Parse GlobalSettingsModel strictly from JSON dictionary."""
        if not isinstance(data, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION,
                code=StatusCode.INVALID_PARAMETER,
            )
        return cls().with_updates(data)

    @classmethod
    def from_dict_lenient(cls, data: object) -> tuple["GlobalSettingsModel", list[str]]:
        """Parse GlobalSettingsModel per-field, preserving valid fields and warning on bad ones."""
        if not isinstance(data, dict):
            return (cls(), [SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION])

        current = cls()
        warnings: list[str] = []
        for field_key, field_val in data.items():
            single_res = current.with_updates({str(field_key): field_val})
            updated = single_res.m_get_data()
            if single_res.m_is_ok() and updated is not None:
                current = updated
            else:
                warnings.append(f"Global field '{field_key}': {single_res.m_get_message()}")
        return (current, warnings)


class NodeSettingsModel:
    """Per-node configuration snapshot (enabled/bypassed, local mode, preset, params)."""

    def __init__(
        self,
        node_id: str,
        enabled: bool = True,
        mode: NodeConfigMode = NodeConfigMode.BASIC,
        active_preset: str | None = None,
        params: dict[str, object] | None = None,
    ) -> None:
        self.m_node_id: str = node_id
        self.m_enabled: bool = enabled
        self._mode: NodeConfigMode = mode
        self._active_preset: str | None = active_preset
        self._params: dict[str, object] = deepcopy(params) if params is not None else {}

    def m_get_node_id(self) -> str:
        """Return canonical node identifier."""
        return self.m_node_id

    def is_enabled(self) -> bool:
        """Return True if node is active (not bypassed)."""
        return self.m_enabled

    def m_is_bypassed(self) -> bool:
        """Return True if node is bypassed."""
        return not self.m_enabled

    def get_mode(self) -> NodeConfigMode:
        """Return node configuration mode (BASIC or ADVANCED)."""
        return self._mode

    def get_active_preset(self) -> str | None:
        """Return active per-node preset key or None."""
        return self._active_preset

    def get_params(self) -> dict[str, object]:
        """Return deep copy of node parameter dictionary."""
        return deepcopy(self._params)

    def clone(self) -> "NodeSettingsModel":
        """Return an independent copy of this NodeSettingsModel."""
        return NodeSettingsModel(
            node_id=self.m_node_id,
            enabled=self.m_enabled,
            mode=self._mode,
            active_preset=self._active_preset,
            params=self._params,
        )

    def with_updates(
        self,
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
        params: dict[str, object] | None = None,
        active_preset: str | None = None,
        clear_active_preset: bool = False,
    ) -> "NodeSettingsModel":
        """Return updated NodeSettingsModel merging supplied fields."""
        next_enabled = self.m_enabled if enabled is None else enabled
        next_mode = self._mode if mode is None else mode
        next_preset = (
            None
            if clear_active_preset
            else (active_preset if active_preset is not None else self._active_preset)
        )
        next_params = deepcopy(self._params)
        if params is not None:
            for k, v in params.items():
                key_str = k
                if key_str == SettingsJsonKeys.ACTIVE_PRESET_LEGACY:
                    next_preset = v if isinstance(v, str) and v.strip() else None
                    continue
                if key_str in (
                    SettingsJsonKeys.BYPASSED,
                    SettingsJsonKeys.ENABLED,
                    SettingsJsonKeys.MODE,
                    SettingsJsonKeys.ACTIVE_PRESET,
                ):
                    continue
                next_params[key_str] = deepcopy(v)
        return NodeSettingsModel(
            node_id=self.m_node_id,
            enabled=next_enabled,
            mode=next_mode,
            active_preset=next_preset,
            params=next_params,
        )

    def to_dict(self) -> dict[str, object]:
        """Serialize node settings to canonical JSON dictionary."""
        return {
            SettingsJsonKeys.ENABLED: self.m_enabled,
            SettingsJsonKeys.BYPASSED: not self.m_enabled,
            SettingsJsonKeys.MODE: self._mode.value,
            SettingsJsonKeys.ACTIVE_PRESET: self._active_preset,
            SettingsJsonKeys.PARAMS: deepcopy(self._params),
        }

    @classmethod
    def from_dict(
        cls,
        node_id: str,
        data: object,
        base: "NodeSettingsModel | None" = None,
    ) -> ServiceResult["NodeSettingsModel"]:
        """Parse NodeSettingsModel from JSON dict, optionally merging over a default base."""
        if not isinstance(data, dict):
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY}: '{node_id}'",
                code=StatusCode.INVALID_PARAMETER,
            )
        seed = base.clone() if base is not None else cls(node_id=node_id)

        next_enabled: bool | None = None
        if isinstance(data.get(SettingsJsonKeys.ENABLED), bool):
            next_enabled = bool(data[SettingsJsonKeys.ENABLED])
        elif isinstance(data.get(SettingsJsonKeys.BYPASSED), bool):
            next_enabled = not bool(data[SettingsJsonKeys.BYPASSED])

        next_mode = GlobalSettingsModel.try_parse_mode(data.get(SettingsJsonKeys.MODE))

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
            {str(k): v for k, v in raw_params.items()} if isinstance(raw_params, dict) else None
        )
        return ServiceResult.s_Ok(
            seed.with_updates(
                enabled=next_enabled,
                mode=next_mode,
                params=parsed_params,
                active_preset=next_preset,
                clear_active_preset=clear_preset,
            )
        )


class UserSettingsDocument:
    """Aggregate root holding the complete serializable workstation configuration."""

    def __init__(
        self,
        schema_version: int,
        app_version: str,
        saved_at_iso: str,
        global_settings: GlobalSettingsModel,
        nodes: dict[str, NodeSettingsModel],
        active_nodes: list[str],
        edges: list[GraphEdge],
        node_positions: dict[str, NodePosition2D],
        audition: AuditionSelection,
        ui: UiWindowSettings,
    ) -> None:
        self._schema_version: int = schema_version
        self._app_version: str = app_version
        self._saved_at_iso: str = saved_at_iso
        self._global_settings: GlobalSettingsModel = global_settings
        self._nodes: dict[str, NodeSettingsModel] = {k: v.clone() for k, v in nodes.items()}
        self._active_nodes: list[str] = list(dict.fromkeys(active_nodes))
        self._edges: list[GraphEdge] = list(edges)
        self._node_positions: dict[str, NodePosition2D] = {
            k: NodePosition2D(v.get_x(), v.get_y()) for k, v in node_positions.items()
        }
        self._audition: AuditionSelection = audition
        self._ui: UiWindowSettings = UiWindowSettings(ui.get_width(), ui.get_height())

    def get_schema_version(self) -> int:
        """Return settings schema version."""
        return self._schema_version

    def get_app_version(self) -> str:
        """Return application SemVer string."""
        return self._app_version

    def get_saved_at_iso(self) -> str:
        """Return UTC ISO-8601 timestamp of last persistence."""
        return self._saved_at_iso

    def get_global_settings(self) -> GlobalSettingsModel:
        """Return global settings snapshot."""
        return self._global_settings

    def get_nodes(self) -> dict[str, NodeSettingsModel]:
        """Return cloned map of node_id -> NodeSettingsModel."""
        return {k: v.clone() for k, v in self._nodes.items()}

    def get_active_nodes(self) -> list[str]:
        """Return ordered list of active canvas node IDs."""
        return list(self._active_nodes)

    def get_edges(self) -> list[GraphEdge]:
        """Return list of directed graph edges."""
        return list(self._edges)

    def get_node_positions(self) -> dict[str, NodePosition2D]:
        """Return copy of 2D canvas positions keyed by DOM node ID."""
        return {k: NodePosition2D(v.get_x(), v.get_y()) for k, v in self._node_positions.items()}

    def get_audition(self) -> AuditionSelection:
        """Return active audition selection."""
        return self._audition

    def get_ui(self) -> UiWindowSettings:
        """Return desktop window dimensions."""
        return self._ui

    def with_updates(
        self,
        saved_at_iso: str | None = None,
        global_settings: GlobalSettingsModel | None = None,
        nodes: dict[str, NodeSettingsModel] | None = None,
        active_nodes: list[str] | None = None,
        edges: list[GraphEdge] | None = None,
        node_positions: dict[str, NodePosition2D] | None = None,
        audition: AuditionSelection | None = None,
        ui: UiWindowSettings | None = None,
    ) -> "UserSettingsDocument":
        """Return cloned UserSettingsDocument with supplied sections replaced."""
        return UserSettingsDocument(
            schema_version=self._schema_version,
            app_version=self._app_version,
            saved_at_iso=saved_at_iso if saved_at_iso is not None else self._saved_at_iso,
            global_settings=(
                global_settings if global_settings is not None else self._global_settings.clone()
            ),
            nodes=nodes if nodes is not None else self._nodes,
            active_nodes=active_nodes if active_nodes is not None else self._active_nodes,
            edges=edges if edges is not None else self._edges,
            node_positions=(node_positions if node_positions is not None else self._node_positions),
            audition=audition if audition is not None else self._audition,
            ui=ui if ui is not None else self._ui,
        )

    def with_saved_timestamp(self, saved_at_iso: str) -> "UserSettingsDocument":
        """Return a clone stamped with saved_at_iso."""
        return self.with_updates(saved_at_iso=saved_at_iso)

    def clone(self) -> "UserSettingsDocument":
        """Return a deep copy of the entire settings document."""
        return self.with_updates()

    def to_dict(self) -> dict[str, object]:
        """Serialize complete settings document to canonical JSON dictionary."""
        return {
            SettingsJsonKeys.SCHEMA_VERSION: self._schema_version,
            SettingsJsonKeys.APP_VERSION: self._app_version,
            SettingsJsonKeys.SAVED_AT_ISO: self._saved_at_iso,
            SettingsJsonKeys.GLOBAL: self._global_settings.to_dict(),
            SettingsJsonKeys.NODES: {k: v.to_dict() for k, v in self._nodes.items()},
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: list(self._active_nodes),
                SettingsJsonKeys.EDGES: [e.m_to_dict() for e in self._edges],
                SettingsJsonKeys.AUDITION: self._audition.m_to_dict(),
            },
            SettingsJsonKeys.LAYOUT: {
                SettingsJsonKeys.NODE_POSITIONS: {
                    k: v.to_dict() for k, v in self._node_positions.items()
                }
            },
            SettingsJsonKeys.UI: self._ui.to_dict(),
        }

    @classmethod
    def _normalize_active_nodes(cls, raw_active: list[object]) -> list[str]:
        """Normalize active node IDs and guarantee mandatory input/output endpoints."""
        cleaned = [
            NodeIdNormalizer.normalize(item)
            for item in raw_active
            if isinstance(item, str) and item.strip()
        ]
        for required_id in (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID):
            if required_id not in cleaned:
                cleaned.append(required_id)
        return list(dict.fromkeys(cleaned))

    @classmethod
    def from_dict(
        cls,
        raw: object,
        strict: bool = False,
    ) -> ServiceResult["UserSettingsDocument"]:
        """Parse settings JSON object (strict for PUT API, lenient per-field for disk load)."""
        if not isinstance(raw, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                code=StatusCode.INVALID_PARAMETER,
            )

        defaults = DefaultSettingsFactory.create_default_document()
        raw_ver = raw.get(
            SettingsJsonKeys.SCHEMA_VERSION,
            SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
        )
        parsed_ver = NumericClampHelper.parse_int(raw_ver)
        if parsed_ver is None or parsed_ver < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_SCHEMA_VERSION,
                code=StatusCode.INVALID_PARAMETER,
            )
        if parsed_ver > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_FUTURE_SCHEMA_VERSION,
                code=StatusCode.INVALID_PARAMETER,
            )

        app_ver = str(raw.get(SettingsJsonKeys.APP_VERSION, AppMetadata.VERSION))
        saved_iso = str(raw.get(SettingsJsonKeys.SAVED_AT_ISO, defaults.get_saved_at_iso()))

        global_cfg = defaults.get_global_settings()
        if SettingsJsonKeys.GLOBAL in raw:
            raw_global = raw[SettingsJsonKeys.GLOBAL]
            if strict:
                g_res = GlobalSettingsModel.from_dict(raw_global)
                g_obj = g_res.m_get_data()
                if g_res.m_is_err() or g_obj is None:
                    return ServiceResult.s_Err(
                        g_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                    )
                global_cfg = g_obj
            else:
                global_cfg, _ = GlobalSettingsModel.from_dict_lenient(raw_global)

        merged_nodes = defaults.get_nodes()
        if SettingsJsonKeys.NODES in raw:
            raw_nodes = raw[SettingsJsonKeys.NODES]
            if not isinstance(raw_nodes, dict):
                if strict:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_NODES_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                for raw_id, node_payload in raw_nodes.items():
                    nid = NodeIdNormalizer.normalize(str(raw_id))
                    base_node = merged_nodes.get(nid)
                    node_res = NodeSettingsModel.from_dict(nid, node_payload, base=base_node)
                    parsed_node = node_res.m_get_data()
                    if node_res.m_is_err() or parsed_node is None:
                        if strict:
                            return ServiceResult.s_Err(
                                node_res.m_get_message(),
                                code=StatusCode.INVALID_PARAMETER,
                            )
                        continue
                    merged_nodes[nid] = parsed_node

        active_nodes = defaults.get_active_nodes()
        edges = defaults.get_edges()
        audition = defaults.get_audition()

        if SettingsJsonKeys.GRAPH in raw:
            raw_graph = raw[SettingsJsonKeys.GRAPH]
            if not isinstance(raw_graph, dict):
                if strict:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                if SettingsJsonKeys.ACTIVE_NODES in raw_graph:
                    raw_active = raw_graph[SettingsJsonKeys.ACTIVE_NODES]
                    if not isinstance(raw_active, list):
                        if strict:
                            return ServiceResult.s_Err(
                                SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES,
                                code=StatusCode.INVALID_PARAMETER,
                            )
                    else:
                        active_nodes = cls._normalize_active_nodes(raw_active)

                if SettingsJsonKeys.EDGES in raw_graph:
                    raw_edges = raw_graph[SettingsJsonKeys.EDGES]
                    if not isinstance(raw_edges, list):
                        if strict:
                            return ServiceResult.s_Err(
                                SettingsSchemaConstants.MSG_INVALID_EDGES_LIST,
                                code=StatusCode.INVALID_PARAMETER,
                            )
                    else:
                        parsed_edges: list[GraphEdge] = []
                        valid_edges = True
                        for item in raw_edges:
                            edge_res = (
                                GraphEdgeParser.parse(item) if isinstance(item, dict) else None
                            )
                            edge_obj = edge_res.m_get_data() if edge_res is not None else None
                            if edge_res is None or edge_res.m_is_err() or edge_obj is None:
                                if strict:
                                    err_msg = (
                                        edge_res.m_get_message()
                                        if edge_res is not None
                                        else SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
                                    )
                                    return ServiceResult.s_Err(
                                        err_msg,
                                        code=StatusCode.INVALID_PARAMETER,
                                    )
                                valid_edges = False
                                break
                            parsed_edges.append(edge_obj)
                        if valid_edges:
                            edges = parsed_edges

                if SettingsJsonKeys.AUDITION in raw_graph:
                    raw_aud = raw_graph[SettingsJsonKeys.AUDITION]
                    if not isinstance(raw_aud, dict):
                        if strict:
                            return ServiceResult.s_Err(
                                SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
                                code=StatusCode.INVALID_PARAMETER,
                            )
                    else:
                        raw_mode = raw_aud.get(SettingsJsonKeys.MODE)
                        parsed_mode = (
                            AuditionSelection.s_TryParseMode(raw_mode)
                            if raw_mode is not None
                            else None
                        )
                        if raw_mode is not None and parsed_mode is None and strict:
                            return ServiceResult.s_Err(
                                SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
                                code=StatusCode.INVALID_PARAMETER,
                            )
                        sel_ids = raw_aud.get(SettingsJsonKeys.SELECTED_NODE_IDS)
                        if isinstance(sel_ids, list):
                            norm_ids = [
                                NodeIdNormalizer.normalize(str(nid))
                                for nid in sel_ids
                                if str(nid).strip()
                            ]
                            audition = AuditionSelection.s_FromNodeIds(
                                norm_ids,
                                explicit_mode=parsed_mode,
                            )
                        elif strict:
                            return ServiceResult.s_Err(
                                SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION,
                                code=StatusCode.INVALID_PARAMETER,
                            )

        merged_positions = defaults.get_node_positions()
        if SettingsJsonKeys.LAYOUT in raw:
            raw_layout = raw[SettingsJsonKeys.LAYOUT]
            if not isinstance(raw_layout, dict):
                if strict:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                raw_pos_map = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
                if isinstance(raw_pos_map, dict):
                    for raw_key, pos_val in raw_pos_map.items():
                        dom_key = DefaultSettingsFactory.to_dom_node_id(str(raw_key))
                        pos_res = NodePosition2D.from_dict(pos_val)
                        pos_obj = pos_res.m_get_data()
                        if pos_res.m_is_err() or pos_obj is None:
                            if strict:
                                return ServiceResult.s_Err(
                                    pos_res.m_get_message(),
                                    code=StatusCode.INVALID_PARAMETER,
                                )
                            continue
                        merged_positions[dom_key] = pos_obj

        ui_cfg = defaults.get_ui()
        if SettingsJsonKeys.UI in raw:
            ui_res = UiWindowSettings.from_dict(raw[SettingsJsonKeys.UI])
            ui_obj = ui_res.m_get_data()
            if ui_res.m_is_err() or ui_obj is None:
                if strict:
                    return ServiceResult.s_Err(
                        ui_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                    )
            else:
                ui_cfg = ui_obj

        doc = cls(
            schema_version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
            app_version=app_ver,
            saved_at_iso=saved_iso,
            global_settings=global_cfg,
            nodes=merged_nodes,
            active_nodes=active_nodes,
            edges=edges,
            node_positions=merged_positions,
            audition=audition,
            ui=ui_cfg,
        )
        return ServiceResult.s_Ok(doc, SettingsSchemaConstants.MSG_DOCUMENT_PARSED)


class DefaultSettingsFactory:
    """Single source of truth for factory-default node params, positions, and topology."""

    DEFAULT_ACTIVE_NODE_IDS: ClassVar[tuple[str, ...]] = (
        "input",
        "aec",
        "gate",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )

    DEFAULT_EDGE_CHAIN: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "denoise"),
        ("denoise", "hpf"),
        ("hpf", "comp"),
        ("comp", "eq"),
        ("eq", "limiter"),
        ("limiter", "output"),
    )

    DEFAULT_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (40.0, 70.0),
        "node-aec": (260.0, 70.0),
        "node-gate": (480.0, 70.0),
        "node-denoise": (700.0, 70.0),
        "node-hpf": (920.0, 70.0),
        "node-anc-input": (40.0, 225.0),
        "node-anc-filter": (260.0, 225.0),
        "node-comp": (40.0, 380.0),
        "node-eq": (260.0, 380.0),
        "node-limiter": (480.0, 380.0),
        "node-output": (700.0, 380.0),
    }

    DEFAULT_NODE_PARAMS: ClassVar[dict[str, dict[str, object]]] = {
        "input": {
            "dev": "Shure MV7",
            "trim": 0.0,
            "dcBlock": True,
            "phaseInvert": False,
            "gainSmoothMs": 5.0,
        },
        "aec": {
            "cancelSpeakerLoop": True,
            "refDevice": "default",
            "aecStrength": 75,
            "tailMs": 128.0,
            "delayMode": "auto",
            "manualDelayMs": 0.0,
            "stepSize": 0.45,
            "dtdSensitivity": 0.55,
            "resDepthDb": 18.0,
            "gainFloorDb": -24.0,
            "dereverbEnabled": False,
            "dereverbStrength": 45,
            "roomRt60Ms": 450.0,
            "earlyReflectMs": 32.0,
            "divergenceGuard": True,
        },
        "anc_input": {
            "dev": "Realtek Audio (Rear Ambient Mic)",
            "trim": 0.0,
            "delayComp": 2.5,
            "phaseInvert": False,
        },
        "anc_filter": {
            "strength": 85,
            "depthDb": -18.0,
            "phaseAlign": 0.0,
            "leakProtect": 45,
            "filterBand": "Full Band (40 Hz - 8 kHz)",
            "filterOrder": "128 Taps (NLMS)",
            "muStep": 0.015,
        },
        "gate": {
            "thresh": -48.0,
            "closeThresh": -54.0,
            "attack": 2.0,
            "hold": 150,
            "release": 200,
            "floor": -40,
            "detectMode": "RMS",
            "rmsWindowMs": 15.0,
            "sidechainEnabled": True,
            "sidechainHpfHz": 250.0,
            "sidechainLpfHz": 4500.0,
            "autoFloorMargin": True,
        },
        "denoise": {
            "model": "RNNoise",
            "limit": 28,
            "quality": "float32",
            "hopSize": "10 ms (480 spl)",
            "sampleLength": "5 seconds",
            "vadThresh": 0.50,
        },
        "hpf": {
            "cutoff": 85,
            "slope": "18 dB/oct",
            "qFactor": 0.707,
        },
        "comp": {
            "thresh": -20.0,
            "ratio": 3.5,
            "knee": 6.0,
            "attack": 12.0,
            "release": 100.0,
            "lookahead": 0.0,
            "makeup": 2.5,
            "whisperBoost": 4.5,
            "yellTame": 45.0,
            "targetVol": 0.0,
            "detectMode": "RMS",
            "rmsWindowMs": 10.0,
            "sidechainHpfHz": 100.0,
            "autoRelease": True,
        },
        "eq": {
            "bandCount": 10,
            "frequencies": [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
            "gains": [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0],
            "curveType": "bezier",
            "lockHorizontal": True,
            "lockVertical": False,
            "outGain": 0.0,
        },
        "limiter": {
            "ceiling": -1.0,
            "release": 35.0,
            "lookahead": 1.5,
            "holdMs": 0.5,
            "reactionMode": "fast",
            "truePeak": True,
            "autoRelease": True,
        },
        "output": {
            "dest": "VB-Cable In",
            "gain": 0.0,
            "outputCap": 0.0,
            "gainSmoothMs": 5.0,
        },
    }

    @classmethod
    def utc_now_iso(cls) -> str:
        """Return current UTC ISO-8601 timestamp string."""
        return datetime.now(timezone.utc).isoformat()

    @classmethod
    def to_dom_node_id(cls, raw_id: str) -> str:
        """Convert canonical node_id (e.g. 'anc_input') into DOM ID ('node-anc-input')."""
        norm = NodeIdNormalizer.normalize(raw_id)
        hyphenated = norm.replace(
            SettingsSchemaConstants.ANCHOR_UNDERSCORE,
            SettingsSchemaConstants.ANCHOR_HYPHEN,
        )
        return f"{SettingsSchemaConstants.DOM_PREFIX}{hyphenated}"

    @classmethod
    def create_default_nodes(cls) -> dict[str, NodeSettingsModel]:
        """Build all 10 default NodeSettingsModel objects matching mockup.js."""
        return {
            node_id: NodeSettingsModel(
                node_id=node_id,
                enabled=True,
                mode=NodeConfigMode.BASIC,
                active_preset=None,
                params=deepcopy(params),
            )
            for node_id, params in cls.DEFAULT_NODE_PARAMS.items()
        }

    @classmethod
    def create_default_active_nodes(cls) -> list[str]:
        """Return default 8 active canvas node IDs."""
        return list(cls.DEFAULT_ACTIVE_NODE_IDS)

    @classmethod
    def create_default_edges(cls) -> list[GraphEdge]:
        """Return default 7 linear GraphEdge objects."""
        return [GraphEdge(src, dst) for src, dst in cls.DEFAULT_EDGE_CHAIN]

    @classmethod
    def create_default_positions(cls) -> dict[str, NodePosition2D]:
        """Return default 2D canvas positions for all 10 nodes."""
        return {
            dom_id: NodePosition2D(x=coords[0], y=coords[1])
            for dom_id, coords in cls.DEFAULT_NODE_POSITIONS.items()
        }

    @classmethod
    def create_default_document(cls) -> UserSettingsDocument:
        """Build complete factory-default UserSettingsDocument."""
        return UserSettingsDocument(
            schema_version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
            app_version=AppMetadata.VERSION,
            saved_at_iso=cls.utc_now_iso(),
            global_settings=GlobalSettingsModel(),
            nodes=cls.create_default_nodes(),
            active_nodes=cls.create_default_active_nodes(),
            edges=cls.create_default_edges(),
            node_positions=cls.create_default_positions(),
            audition=AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID]),
            ui=UiWindowSettings(),
        )


class SettingsSchemaMigrator:
    """Upgrades older settings dictionaries to CURRENT_SCHEMA_VERSION sequentially."""

    LEGACY_V1_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "output")
    LEGACY_V1_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (("input", "output"),)
    V2_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "gate", "aec", "output")
    V2_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "aec"),
        ("aec", "output"),
    )
    V3_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "aec", "gate", "output")
    V3_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "output"),
    )
    V4_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "aec",
        "gate",
        "comp",
        "limiter",
        "output",
    )
    V4_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "comp"),
        ("comp", "limiter"),
        ("limiter", "output"),
    )
    V3_LEGACY_COMP_PARAMS: ClassVar[dict[str, object]] = {
        "thresh": -20.0,
        "ratio": 3.5,
        "knee": 6.0,
        "attack": 12.0,
        "release": 100.0,
        "lookahead": 1.5,
        "makeup": 4.0,
        "whisperBoost": 6.0,
        "yellTame": 50.0,
        "targetVol": 0.0,
    }
    V3_LEGACY_LIMITER_PARAMS: ClassVar[dict[str, object]] = {
        "ceiling": -1.0,
        "release": 40.0,
        "lookahead": 1.5,
        "reactionMode": "fast",
        "truePeak": True,
    }
    V2_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "aec",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    V2_FULL_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "aec"),
        ("aec", "denoise"),
        ("denoise", "hpf"),
        ("hpf", "comp"),
        ("comp", "eq"),
        ("eq", "limiter"),
        ("limiter", "output"),
    )
    V2_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (40.0, 70.0),
        "node-gate": (260.0, 70.0),
        "node-aec": (480.0, 70.0),
        "node-denoise": (700.0, 70.0),
        "node-hpf": (920.0, 70.0),
        "node-anc-input": (40.0, 225.0),
        "node-anc-filter": (260.0, 225.0),
        "node-comp": (40.0, 380.0),
        "node-eq": (260.0, 380.0),
        "node-limiter": (480.0, 380.0),
        "node-output": (700.0, 380.0),
    }
    V2_LEGACY_GATE_PARAMS: ClassVar[dict[str, float]] = {
        "thresh": -42.0,
        "closeThresh": -48.0,
        "hold": 60.0,
        "release": 120.0,
        "floor": -80.0,
    }
    LEGACY_V1_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    LEGACY_V1_FULL_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "denoise"),
        ("denoise", "hpf"),
        ("hpf", "comp"),
        ("comp", "eq"),
        ("eq", "limiter"),
        ("limiter", "output"),
    )
    LEGACY_V1_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (50.0, 70.0),
        "node-aec": (280.0, 210.0),
        "node-anc-input": (50.0, 240.0),
        "node-anc-filter": (280.0, 155.0),
        "node-gate": (280.0, 70.0),
        "node-denoise": (510.0, 70.0),
        "node-hpf": (740.0, 70.0),
        "node-comp": (50.0, 380.0),
        "node-eq": (280.0, 380.0),
        "node-limiter": (510.0, 380.0),
        "node-output": (740.0, 380.0),
    }
    COORD_MATCH_TOLERANCE: ClassVar[float] = 1e-3

    @classmethod
    def needs_migration(cls, raw: dict[str, object]) -> bool:
        """Return True if raw payload has a schema_version older than current."""
        parsed = NumericClampHelper.parse_int(
            raw.get(SettingsJsonKeys.SCHEMA_VERSION, SettingsSchemaConstants.SCHEMA_V0)
        )
        if parsed is None:
            return False
        return (
            SettingsSchemaConstants.MIN_SCHEMA_VERSION
            <= parsed
            < SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )

    @classmethod
    def _matches_topology(
        cls,
        norm_active: tuple[str, ...],
        edge_pairs: tuple[tuple[str, str], ...] | None,
        expected_nodes: tuple[str, ...],
        expected_edges: tuple[tuple[str, str], ...],
    ) -> bool:
        """Return True when active nodes and edges match expected sets regardless of serialization
        order.
        """
        if edge_pairs is None:
            return False
        return (
            len(norm_active) == len(expected_nodes)
            and frozenset(norm_active) == frozenset(expected_nodes)
            and len(edge_pairs) == len(expected_edges)
            and frozenset(edge_pairs) == frozenset(expected_edges)
        )

    @classmethod
    def _extract_edge_pairs(cls, raw_edges: object) -> tuple[tuple[str, str], ...] | None:
        """Normalize raw JSON edge list into canonical (src, dst) tuples."""
        if not isinstance(raw_edges, list):
            return None
        pairs: list[tuple[str, str]] = []
        for item in raw_edges:
            if not isinstance(item, dict):
                return None
            edge_res = GraphEdgeParser.parse(item)
            edge_obj = edge_res.m_get_data()
            if edge_res.m_is_err() or edge_obj is None:
                return None
            pairs.append((edge_obj.m_get_source_id(), edge_obj.m_get_target_id()))
        return tuple(pairs)

    @classmethod
    def _matches_legacy_v1_positions(cls, raw_positions: dict[str, object]) -> bool:
        """Return True if every stored coordinate matches untouched legacy v1 defaults."""
        if not raw_positions:
            return False
        for raw_key, pos_val in raw_positions.items():
            dom_key = DefaultSettingsFactory.to_dom_node_id(raw_key)
            expected = cls.LEGACY_V1_NODE_POSITIONS.get(dom_key)
            if expected is None or not isinstance(pos_val, dict):
                return False
            px = NumericClampHelper.parse_float(pos_val.get(SettingsJsonKeys.X))
            py = NumericClampHelper.parse_float(pos_val.get(SettingsJsonKeys.Y))
            if px is None or py is None:
                return False
            if (
                abs(px - expected[0]) > cls.COORD_MATCH_TOLERANCE
                or abs(py - expected[1]) > cls.COORD_MATCH_TOLERANCE
            ):
                return False
        return True

    @classmethod
    def _upgrade_v0_to_v1(cls, upgraded: dict[str, object]) -> bool:
        """Promote legacy v0 flat keys into nested global/nodes/graph/layout/ui sections."""
        global_sec = upgraded.get(SettingsJsonKeys.GLOBAL)
        if not isinstance(global_sec, dict):
            global_sec = {}
            upgraded[SettingsJsonKeys.GLOBAL] = global_sec
        for flat_key in (
            SettingsJsonKeys.APP_MODE,
            SettingsJsonKeys.ACTIVE_OVERARCHING,
            SettingsJsonKeys.HARDWARE_TIER,
            SettingsJsonKeys.BUFFER_SIZE,
            SettingsJsonKeys.BUFFER_ALIAS,
            SettingsJsonKeys.MIC_ALIAS,
            SettingsJsonKeys.INPUT_DEVICE_NAME,
        ):
            if flat_key in upgraded and flat_key not in global_sec:
                global_sec[flat_key] = upgraded.pop(flat_key)

        upgraded.setdefault(SettingsJsonKeys.NODES, {})
        upgraded.setdefault(SettingsJsonKeys.GRAPH, {})
        upgraded.setdefault(SettingsJsonKeys.LAYOUT, {})
        upgraded.setdefault(SettingsJsonKeys.UI, {})
        upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V1
        return True

    @classmethod
    def _upgrade_v1_to_v2(cls, upgraded: dict[str, object]) -> bool:
        """Upgrade untouched v1 default topologies and 5+4 grid coordinates to v2."""
        raw_graph = upgraded.get(SettingsJsonKeys.GRAPH)
        if isinstance(raw_graph, dict):
            raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
            raw_edges = raw_graph.get(SettingsJsonKeys.EDGES)
            if isinstance(raw_active, list):
                norm_active = tuple(
                    NodeIdNormalizer.normalize(nid)
                    for nid in raw_active
                    if isinstance(nid, str) and nid.strip()
                )
                edge_pairs = cls._extract_edge_pairs(raw_edges)
                if cls._matches_topology(
                    norm_active,
                    edge_pairs,
                    cls.LEGACY_V1_TEST_ENV_NODES,
                    cls.LEGACY_V1_TEST_ENV_EDGES,
                ):
                    raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V2_TEST_ENV_NODES)
                    raw_graph[SettingsJsonKeys.EDGES] = [
                        GraphEdge(src, dst).m_to_dict() for src, dst in cls.V2_TEST_ENV_EDGES
                    ]
                elif cls._matches_topology(
                    norm_active,
                    edge_pairs,
                    cls.LEGACY_V1_FULL_NODES,
                    cls.LEGACY_V1_FULL_EDGES,
                ):
                    raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V2_FULL_NODES)
                    raw_graph[SettingsJsonKeys.EDGES] = [
                        GraphEdge(src, dst).m_to_dict() for src, dst in cls.V2_FULL_EDGES
                    ]

        raw_layout = upgraded.get(SettingsJsonKeys.LAYOUT)
        if isinstance(raw_layout, dict):
            raw_positions = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
            if isinstance(raw_positions, dict) and cls._matches_legacy_v1_positions(raw_positions):
                raw_layout[SettingsJsonKeys.NODE_POSITIONS] = {
                    dom_id: {
                        SettingsJsonKeys.X: coords[0],
                        SettingsJsonKeys.Y: coords[1],
                    }
                    for dom_id, coords in cls.V2_NODE_POSITIONS.items()
                }

        upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V2
        return True

    @classmethod
    def _matches_v2_gate_aec_coords(cls, raw_positions: dict[str, object]) -> bool:
        """Return True when node-gate and node-aec still sit at untouched V2 coordinates."""
        pos_gate = raw_positions.get(SettingsSchemaConstants.GATE_DOM_ID)
        pos_aec = raw_positions.get(SettingsSchemaConstants.AEC_DOM_ID)
        if not isinstance(pos_gate, dict) or not isinstance(pos_aec, dict):
            return False
        gx = NumericClampHelper.parse_float(pos_gate.get(SettingsJsonKeys.X))
        gy = NumericClampHelper.parse_float(pos_gate.get(SettingsJsonKeys.Y))
        ax = NumericClampHelper.parse_float(pos_aec.get(SettingsJsonKeys.X))
        ay = NumericClampHelper.parse_float(pos_aec.get(SettingsJsonKeys.Y))
        if gx is None or gy is None or ax is None or ay is None:
            return False
        return (
            abs(gx - SettingsSchemaConstants.V2_GATE_DEFAULT_X) <= cls.COORD_MATCH_TOLERANCE
            and abs(gy - SettingsSchemaConstants.V2_GATE_DEFAULT_Y) <= cls.COORD_MATCH_TOLERANCE
            and abs(ax - SettingsSchemaConstants.V2_AEC_DEFAULT_X) <= cls.COORD_MATCH_TOLERANCE
            and abs(ay - SettingsSchemaConstants.V2_AEC_DEFAULT_Y) <= cls.COORD_MATCH_TOLERANCE
        )

    @classmethod
    def _upgrade_v2_gate_params(cls, raw_nodes: dict[str, object]) -> bool:
        """Backfill V3 gate keys and upgrade untouched V2 factory gate defaults."""
        gate_entry = raw_nodes.get(SettingsSchemaConstants.GATE_NODE_ID)
        if not isinstance(gate_entry, dict):
            return False
        gate_params = gate_entry.get(SettingsJsonKeys.PARAMS)
        if not isinstance(gate_params, dict):
            return False
        v3_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS[
            SettingsSchemaConstants.GATE_NODE_ID
        ]
        matches_v2_factory = True
        for key, legacy_val in cls.V2_LEGACY_GATE_PARAMS.items():
            cur_val = NumericClampHelper.parse_float(gate_params.get(key))
            if cur_val is None or abs(cur_val - legacy_val) > cls.COORD_MATCH_TOLERANCE:
                matches_v2_factory = False
                break
        if matches_v2_factory:
            for key in cls.V2_LEGACY_GATE_PARAMS:
                gate_params[key] = v3_defaults[key]
        for key, default_val in v3_defaults.items():
            gate_params.setdefault(key, default_val)
        return True

    @classmethod
    def _upgrade_v2_to_v3(cls, upgraded: dict[str, object]) -> bool:
        """Reorder untouched V2 gate->aec defaults to canonical aec->gate while keeping custom
        graphs.
        """
        raw_graph = upgraded.get(SettingsJsonKeys.GRAPH)
        if isinstance(raw_graph, dict):
            raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
            raw_edges = raw_graph.get(SettingsJsonKeys.EDGES)
            if isinstance(raw_active, list):
                norm_active = tuple(
                    NodeIdNormalizer.normalize(nid)
                    for nid in raw_active
                    if isinstance(nid, str) and nid.strip()
                )
                edge_pairs = cls._extract_edge_pairs(raw_edges)
                if cls._matches_topology(
                    norm_active,
                    edge_pairs,
                    cls.V2_TEST_ENV_NODES,
                    cls.V2_TEST_ENV_EDGES,
                ):
                    raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V3_TEST_ENV_NODES)
                    raw_graph[SettingsJsonKeys.EDGES] = [
                        GraphEdge(src, dst).m_to_dict() for src, dst in cls.V3_TEST_ENV_EDGES
                    ]
                elif cls._matches_topology(
                    norm_active,
                    edge_pairs,
                    cls.V2_FULL_NODES,
                    cls.V2_FULL_EDGES,
                ):
                    raw_graph[SettingsJsonKeys.ACTIVE_NODES] = (
                        DefaultSettingsFactory.create_default_active_nodes()
                    )
                    raw_graph[SettingsJsonKeys.EDGES] = [
                        edge.m_to_dict() for edge in DefaultSettingsFactory.create_default_edges()
                    ]

        raw_layout = upgraded.get(SettingsJsonKeys.LAYOUT)
        if isinstance(raw_layout, dict):
            raw_positions = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
            if isinstance(raw_positions, dict) and cls._matches_v2_gate_aec_coords(raw_positions):
                aec_coords = DefaultSettingsFactory.DEFAULT_NODE_POSITIONS[
                    SettingsSchemaConstants.AEC_DOM_ID
                ]
                gate_coords = DefaultSettingsFactory.DEFAULT_NODE_POSITIONS[
                    SettingsSchemaConstants.GATE_DOM_ID
                ]
                raw_positions[SettingsSchemaConstants.AEC_DOM_ID] = {
                    SettingsJsonKeys.X: aec_coords[0],
                    SettingsJsonKeys.Y: aec_coords[1],
                }
                raw_positions[SettingsSchemaConstants.GATE_DOM_ID] = {
                    SettingsJsonKeys.X: gate_coords[0],
                    SettingsJsonKeys.Y: gate_coords[1],
                }

        raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
        if isinstance(raw_nodes, dict):
            cls._upgrade_v2_gate_params(raw_nodes)

        upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V3
        return True

    @classmethod
    def _param_value_matches(cls, current: object, legacy: object) -> bool:
        """Return True when a stored value equals a legacy factory value (strict on type)."""
        if isinstance(legacy, bool):
            return isinstance(current, bool) and current is legacy
        if isinstance(legacy, str):
            return isinstance(current, str) and current == legacy
        if isinstance(current, bool) or not isinstance(current, (int, float)):
            return False
        legacy_num = NumericClampHelper.parse_float(legacy)
        current_num = NumericClampHelper.parse_float(current)
        if legacy_num is None or current_num is None:
            return False
        return abs(current_num - legacy_num) <= SettingsSchemaConstants.PARAM_MATCH_TOLERANCE

    @classmethod
    def _matches_legacy_params(
        cls,
        params: dict[str, object],
        legacy: dict[str, object],
    ) -> bool:
        """Return True only when every legacy factory key is present with its legacy value."""
        return all(
            key in params and cls._param_value_matches(params[key], legacy_val)
            for key, legacy_val in legacy.items()
        )

    @classmethod
    def _find_node_params(
        cls,
        raw_nodes: dict[str, object],
        node_id: str,
    ) -> dict[str, object] | None:
        """Return the live params dict of a node entry, matching canonical or DOM-style ids."""
        for raw_id, entry in raw_nodes.items():
            if NodeIdNormalizer.normalize(raw_id) != node_id or not isinstance(entry, dict):
                continue
            params = entry.get(SettingsJsonKeys.PARAMS)
            if isinstance(params, dict):
                return params
        return None

    @classmethod
    def _upgrade_v3_node_params(
        cls,
        raw_nodes: dict[str, object],
        node_id: str,
        legacy: dict[str, object],
    ) -> bool:
        """Refresh untouched V3 factory params to V4 defaults and backfill new keys."""
        params = cls._find_node_params(raw_nodes, node_id)
        if params is None:
            return False
        v4_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS[node_id]
        if cls._matches_legacy_params(params, legacy):
            for key in legacy:
                params[key] = v4_defaults[key]
        for key, default_val in v4_defaults.items():
            params.setdefault(key, deepcopy(default_val))
        return True

    @classmethod
    def _upgrade_v3_to_v4(cls, upgraded: dict[str, object]) -> bool:
        """Chain comp/limiter into the untouched V3 test-env graph and refresh factory params."""
        raw_graph = upgraded.get(SettingsJsonKeys.GRAPH)
        if isinstance(raw_graph, dict):
            raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
            if isinstance(raw_active, list):
                norm_active = tuple(
                    NodeIdNormalizer.normalize(nid)
                    for nid in raw_active
                    if isinstance(nid, str) and nid.strip()
                )
                edge_pairs = cls._extract_edge_pairs(raw_graph.get(SettingsJsonKeys.EDGES))
                if cls._matches_topology(
                    norm_active,
                    edge_pairs,
                    cls.V3_TEST_ENV_NODES,
                    cls.V3_TEST_ENV_EDGES,
                ):
                    raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V4_TEST_ENV_NODES)
                    raw_graph[SettingsJsonKeys.EDGES] = [
                        GraphEdge(src, dst).m_to_dict() for src, dst in cls.V4_TEST_ENV_EDGES
                    ]

        raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
        if isinstance(raw_nodes, dict):
            cls._upgrade_v3_node_params(
                raw_nodes,
                SettingsSchemaConstants.COMP_NODE_ID,
                cls.V3_LEGACY_COMP_PARAMS,
            )
            cls._upgrade_v3_node_params(
                raw_nodes,
                SettingsSchemaConstants.LIMITER_NODE_ID,
                cls.V3_LEGACY_LIMITER_PARAMS,
            )

        upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        return True

    @classmethod
    def migrate(cls, raw: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Upgrade legacy schema payloads sequentially or reject invalid/future versions."""
        if not isinstance(raw, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                code=StatusCode.INVALID_PARAMETER,
            )

        raw_ver = raw.get(SettingsJsonKeys.SCHEMA_VERSION, SettingsSchemaConstants.SCHEMA_V0)
        if isinstance(raw_ver, bool):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_SCHEMA_VERSION,
                code=StatusCode.INVALID_PARAMETER,
            )
        parsed_ver = NumericClampHelper.parse_int(raw_ver)
        if parsed_ver is None or parsed_ver < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_SCHEMA_VERSION,
                code=StatusCode.INVALID_PARAMETER,
            )
        if parsed_ver > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_FUTURE_SCHEMA_VERSION,
                code=StatusCode.INVALID_PARAMETER,
            )

        upgraded = deepcopy(raw)
        current_ver = parsed_ver
        if current_ver == SettingsSchemaConstants.SCHEMA_V0:
            cls._upgrade_v0_to_v1(upgraded)
            current_ver = SettingsSchemaConstants.SCHEMA_V1
        if current_ver == SettingsSchemaConstants.SCHEMA_V1:
            cls._upgrade_v1_to_v2(upgraded)
            current_ver = SettingsSchemaConstants.SCHEMA_V2
        if current_ver == SettingsSchemaConstants.SCHEMA_V2:
            cls._upgrade_v2_to_v3(upgraded)
            current_ver = SettingsSchemaConstants.SCHEMA_V3
        if current_ver == SettingsSchemaConstants.SCHEMA_V3:
            cls._upgrade_v3_to_v4(upgraded)
            current_ver = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        upgraded[SettingsJsonKeys.SCHEMA_VERSION] = current_ver

        return ServiceResult.s_Ok(upgraded, SettingsSchemaConstants.MSG_MIGRATED_OK)


__all__ = [
    "SettingsSchemaConstants",
    "SettingsJsonKeys",
    "HardwareTier",
    "OverarchingPresetId",
    "NumericClampHelper",
    "NodePosition2D",
    "UiWindowSettings",
    "GlobalSettingsModel",
    "NodeSettingsModel",
    "UserSettingsDocument",
    "DefaultSettingsFactory",
    "SettingsSchemaMigrator",
]
