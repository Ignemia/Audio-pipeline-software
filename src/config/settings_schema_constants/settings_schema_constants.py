"""Centralized schema versions, filenames, bounds, defaults, and diagnostic messages."""

from src import AppMetadata
from src.audio import BufferSizePreset
from src.dsp_core import NodeIds
from src.dsp_nodes.eq import EqConstants
from src.dsp_nodes.io_common import IoNodeConstants


class SettingsSchemaConstants:
    """Centralized schema versions, filenames, bounds, defaults, and diagnostic messages."""

    CURRENT_SCHEMA_VERSION: int = 9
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
    PARAM_MATCH_TOLERANCE: float = 1e-3
    # Old default master destination; settings that still hold it read as None.
    LEGACY_DEFAULT_DEST: str = IoNodeConstants.DEFAULT_OUTPUT_DEST
    # Moved bands keep a little more than the eq node requires (EQ-R13), as in the webapp.
    EQ_BAND_GAP_MARGIN_HZ: float = 0.01
    EQ_BAND_DIGITS: int = 2
    EQ_MIN_BAND_GAP_HZ: float = round(
        EqConstants.MIN_SPACING_HZ + EQ_BAND_GAP_MARGIN_HZ, EQ_BAND_DIGITS
    )
    EQ_MAX_BAND_HZ: float = EqConstants.MAX_FREQUENCY_HZ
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
    APP_DIR_NAME: str = "SimplyVoice"
    FORMER_APP_DIR_NAME: str = "ResonantAudio"  # settings of earlier versions are copied from here
    SETTINGS_FILENAME: str = "settings.json"
    BACKUP_SUFFIX: str = ".bak"
    BACKUP_FILENAME: str = f"{SETTINGS_FILENAME}{BACKUP_SUFFIX}"
    TEMP_SUFFIX: str = ".tmp"
    CORRUPT_SUFFIX_PREFIX: str = ".corrupt."
    ENV_CONFIG_DIR: str = "SIMPLY_VOICE_CONFIG_DIR"
    FORMER_ENV_CONFIG_DIR: str = "RESONANT_AUDIO_CONFIG_DIR"  # read when the new one is not set
    MAX_SETTINGS_FILE_MIB: int = 2
    MAX_SETTINGS_FILE_BYTES: int = MAX_SETTINGS_FILE_MIB * 1_048_576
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
        f"Settings file was created by a newer {AppMetadata.NAME} schema version"
    )
    MSG_INVALID_ROOT: str = "Settings payload root must be a JSON object"
    MSG_INVALID_BUFFER: str = "Unsupported buffer size; expected {}, or {}".format(
        ", ".join(str(preset.value) for preset in list(BufferSizePreset)[:-1]),
        list(BufferSizePreset)[-1].value,
    )
    MSG_INVALID_SAMPLE_RATE: str = "Sample rate outside supported DSP bounds"
    MSG_INVALID_APP_MODE: str = "Unsupported app_mode; expected 'basic' or 'adv'"
    MSG_INVALID_GAME_WARNING: str = "game_warning must be true or false"
    MSG_INVALID_PROFILE: str = "Unknown usage profile"
    MSG_INVALID_HARDWARE_TIER: str = "Unsupported hardware_tier; expected budget, mid, or high"
    MSG_INVALID_OVERARCHING: str = "Unsupported active_overarching preset identifier"
    MSG_INVALID_DEVICE_INDEX: str = "Invalid 'input_device_index'"
    MSG_INVALID_POSITION_ENTRY: str = "Node position entry must be an object"
    MSG_INVALID_POSITION_COORDS: str = "Node position requires finite numeric 'x' and 'y' values"
    MSG_INVALID_UI_PAYLOAD: str = "UI window payload must be an object"
    MSG_INVALID_UI_DIMENSIONS: str = "UI window width/height must be finite integers"
    MSG_INVALID_GLOBAL_SECTION: str = "Global settings section must be an object"
    MSG_GLOBAL_FIELD_REJECTED: str = "Global field '{key}': {reason}"
    MSG_INVALID_KEY: str = "invalid '{key}'"
    MSG_INVALID_ROUTING_FIELD: str = "Invalid routing field"
    MSG_INVALID_NODES_SECTION: str = "Nodes settings section must be an object"
    MSG_INVALID_GRAPH_SECTION: str = "Graph settings section must be an object"
    MSG_INVALID_LAYOUT_SECTION: str = "Layout settings section must be an object"
    MSG_INVALID_NODE_ENTRY: str = "Node settings entry must be an object"
    MSG_INVALID_ACTIVE_NODES: str = "Field 'active_nodes' must be a list of node IDs"
    MSG_INVALID_EDGES_LIST: str = "Field 'edges' must be a list of edge objects"
    MSG_INVALID_AUDITION_SECTION: str = "Field 'audition' must be an object"
    MSG_NODE_NOT_FOUND: str = "Settings node entry not found"
    MSG_MIGRATED_OK: str = "Settings schema migrated cleanly"
    MSG_MIGRATION_FAILED: str = "Settings schema migration failed"
    MSG_DOCUMENT_PARSED: str = "Settings document parsed cleanly"

