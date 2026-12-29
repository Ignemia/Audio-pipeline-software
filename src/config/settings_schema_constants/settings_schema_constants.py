"""Centralized schema versions, bounds, defaults, and diagnostic messages."""

from typing import ClassVar

from src import AppMetadata
from src.audio import BufferSizePreset
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.eq import EqConstants
from src.dsp_nodes.io_common import IoNodeParamKeys


class SettingsSchemaConstants:
    """Centralized schema versions, bounds, defaults, and diagnostic messages."""

    CURRENT_SCHEMA_VERSION: int = 11
    MIN_SCHEMA_VERSION: int = 0
    SCHEMA_V0: int = 0
    SCHEMA_V1: int = 1
    SCHEMA_V2: int = 2
    SCHEMA_V3: int = 3
    SCHEMA_V4: int = 4
    SCHEMA_V5: int = 5
    SCHEMA_V6: int = 6
    SCHEMA_V7: int = 7
    SCHEMA_V8: int = 8
    SCHEMA_V9: int = 9
    SCHEMA_V10: int = 10
    SCHEMA_V11: int = 11
    PARAM_MATCH_TOLERANCE: float = 1e-3
    COORD_MATCH_TOLERANCE: float = 1e-3  # places of cards
    # Old default master destination; settings that still hold it read as None.
    LEGACY_DEFAULT_DEST: str = "VB-Cable In"
    # Parameter names of old files per node; each is read as the name the node takes.
    LEGACY_INPUT_NAMES: ClassVar[dict[str, str]] = {
        "gain": IoNodeParamKeys.TRIM,
        "gain_db": IoNodeParamKeys.TRIM,
    }
    LEGACY_PARAM_NAMES: ClassVar[dict[str, dict[str, str]]] = {
        NodeIds.INPUT: LEGACY_INPUT_NAMES,
        NodeIds.ANC_INPUT: LEGACY_INPUT_NAMES,
        NodeIds.ANC_FILTER: LEGACY_INPUT_NAMES,
        NodeIds.OUTPUT: {"trim": IoNodeParamKeys.GAIN, "gain_db": IoNodeParamKeys.GAIN},
    }
    # Global fields that older files name and no version uses any more.
    REMOVED_HARDWARE_TIER: str = "hardware_tier"  # the app looks at the computer itself
    REMOVED_GLOBAL_FIELDS: ClassVar[frozenset[str]] = frozenset({REMOVED_HARDWARE_TIER})
    # Former defaults that a saved Advanced node still gets for values its file does not name, so
    # that it sounds as before. In Basic mode the strength sets these values.
    LEGACY_ADVANCED_DEFAULTS: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.AEC: {
            AecParamKeys.STEP_SIZE: 0.7425,
            AecParamKeys.DTD_SENSITIVITY: 0.55,
            AecParamKeys.RES_DEPTH_DB: 18.0,
        },
    }
    # Moved bands keep a little more than the eq node requires (EQ-R13), as in the webapp.
    EQ_BAND_GAP_MARGIN_HZ: float = 0.01
    EQ_BAND_DIGITS: int = 2
    EQ_MIN_BAND_GAP_HZ: float = round(
        EqConstants.MIN_SPACING_HZ + EQ_BAND_GAP_MARGIN_HZ, EQ_BAND_DIGITS
    )
    EQ_MAX_BAND_HZ: float = EqConstants.MAX_FREQUENCY_HZ
    COORD_ROUND_DIGITS: int = 2
    JSON_INDENT: int = 2

    # The filters are built for this rate; every device keeps its own, and is resampled.
    INTERNAL_SAMPLE_RATE: int = DspBaseConstants.DEFAULT_SAMPLE_RATE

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
    DEFAULT_MONITOR_DEVICE_NAME: str = ""  # the default output of the page or of the app
    # Older settings hold the words the page showed for its default output.
    LEGACY_MONITOR_DEVICE_NAME: str = "Browser Page Output (OS Default)"

    MSG_INVALID_SCHEMA_VERSION: str = "Invalid settings schema_version"
    MSG_NOT_UPGRADED: str = "The settings have an older schema_version and must be upgraded first"
    MSG_FUTURE_SCHEMA_VERSION: str = (
        f"Settings file was created by a newer {AppMetadata.NAME} schema version"
    )
    REMOVED_DETECTOR: str = "resonant_cnn"  # ResonantVAD, removed on 2026-12-29
    MSG_DETECTOR_REMOVED: str = (
        "The speech detector ResonantVAD is no longer part of the app. The speech gate uses Silero."
    )
    MSG_INVALID_ROOT: str = "Settings payload root must be a JSON object"
    MSG_NO_SECTION: str = "The settings hold no section, so nothing was changed"
    MSG_INVALID_BUFFER: str = "Unsupported buffer size; expected {}, or {}".format(
        ", ".join(str(preset.value) for preset in list(BufferSizePreset)[:-1]),
        list(BufferSizePreset)[-1].value,
    )
    MSG_INVALID_SAMPLE_RATE: str = f"The internal sample rate is always {INTERNAL_SAMPLE_RATE} Hz"
    MSG_INVALID_APP_MODE: str = "Unsupported app_mode; expected {}".format(
        " or ".join(f"'{mode.value}'" for mode in NodeConfigMode)
    )
    MSG_INVALID_GAME_WARNING: str = "game_warning must be true or false"
    MSG_INVALID_PROFILE: str = "Unknown usage profile"
    MSG_PROFILE_FAILED: str = "The usage profile could not be built"
    MSG_INVALID_OVERARCHING: str = "Unsupported active_overarching preset identifier"
    MSG_INVALID_DEVICE_INDEX: str = "Invalid 'input_device_index'"
    MSG_INVALID_POSITION_MAP: str = "Field 'node_positions' must be an object of node coordinates"
    MSG_INVALID_POSITION_ENTRY: str = "Node position entry must be an object"
    MSG_INVALID_POSITION_COORDS: str = "Node position requires finite numeric 'x' and 'y' values"
    MSG_INVALID_UI_PAYLOAD: str = "UI window payload must be an object"
    MSG_INVALID_UI_DIMENSIONS: str = "UI window width/height must be finite integers"
    MSG_INVALID_GLOBAL_SECTION: str = "Global settings section must be an object"
    MSG_GLOBAL_FIELD_REJECTED: str = "Global field '{key}': {reason}"
    MSG_INVALID_KEY: str = "Invalid value for '{key}'"
    MSG_INVALID_NODE_KEY: str = "Invalid value for '{key}' of the node '{node}'"
    MSG_INVALID_ROUTING_FIELD: str = "Invalid routing field"
    MSG_INVALID_NODES_SECTION: str = "Nodes settings section must be an object"
    MSG_INVALID_GRAPH_SECTION: str = "Graph settings section must be an object"
    MSG_INVALID_LAYOUT_SECTION: str = "Layout settings section must be an object"
    MSG_INVALID_NODE_ENTRY: str = "Node settings entry must be an object"
    MSG_INVALID_ACTIVE_NODES: str = "Field 'active_nodes' must be a list of node IDs"
    MSG_INVALID_EDGES_LIST: str = "Field 'edges' must be a list of edge objects"
    MSG_INVALID_AUDITION_SECTION: str = "Field 'audition' must be an object"
    MSG_GRAPH_CYCLE: str = "Settings graph contains a feedback cycle"
    MSG_INVALID_NODE_PARAM: str = "Invalid parameter value for node"
    MSG_SELF_LOOP: str = "Settings graph cannot contain self-loop edges"
    MSG_MIGRATED_OK: str = "Settings schema migrated cleanly"
    MSG_MIGRATION_FAILED: str = "Settings schema migration failed"
    MSG_DOCUMENT_PARSED: str = "Settings document parsed cleanly"

