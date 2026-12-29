"""Centralized schema versions, bounds, defaults, and diagnostic messages."""

from typing import ClassVar

from src import AppMetadata
from src.audio import BufferSizePreset, HostApiType
from src.dsp_core import (
    DspBaseConstants,
    NodeConfigMode,
    NodeIds,
    SettingsVersionConstants,
)
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys


class SettingsSchemaConstants:
    """Centralized schema versions, bounds, defaults, and diagnostic messages."""

    CURRENT_SCHEMA_VERSION: int = SettingsVersionConstants.CURRENT_SCHEMA_VERSION
    MIN_SCHEMA_VERSION: int = 0
    SCHEMA_V0: int = 0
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
    REMOVED_OVERARCHING: str = "active_overarching"  # there is one list of ready-made setups
    OVERARCHING_OWN_VALUES: str = "custom"  # its value when no preset was in use
    REMOVED_GLOBAL_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {REMOVED_HARDWARE_TIER, REMOVED_OVERARCHING}
    )
    # Former defaults that a saved Advanced node still gets for values its file does not name, so
    # that it sounds as before. In Basic mode the strength sets these values.
    LEGACY_ADVANCED_DEFAULTS: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.AEC: {
            AecParamKeys.STEP_SIZE: 0.7425,
            AecParamKeys.DTD_SENSITIVITY: 0.55,
            AecParamKeys.RES_DEPTH_DB: 18.0,
        },
    }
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
    DEFAULT_INPUT_HOST_API: str = HostApiType.WASAPI.value
    DEFAULT_MONITOR_DEVICE_NAME: str = ""  # the default output of the page or of the app
    # Older settings hold the words the page showed for its default output.
    LEGACY_MONITOR_DEVICE_NAME: str = "Browser Page Output (OS Default)"

    MSG_INVALID_SCHEMA_VERSION: str = "The version of the settings cannot be read"
    MSG_NOT_UPGRADED: str = "The settings are from an older version and must be updated first"
    MSG_FUTURE_SCHEMA_VERSION: str = (
        f"The settings file is from a newer version of {AppMetadata.NAME}"
    )
    REMOVED_DETECTOR: str = "resonant_cnn"  # ResonantVAD, removed on 2026-12-29
    MSG_DETECTOR_REMOVED: str = (
        "The speech detector ResonantVAD is no longer part of the app. The speech gate uses Silero."
    )
    MSG_INVALID_ROOT: str = "This is not a settings file of the app"
    MSG_DOCUMENT_NOT_READ: str = "The settings could not be read"
    MSG_NO_SECTION: str = "There are no settings in it, so nothing was changed"
    MSG_INVALID_BUFFER: str = "The buffer size must be {}, or {}".format(
        ", ".join(str(preset.value) for preset in list(BufferSizePreset)[:-1]),
        list(BufferSizePreset)[-1].value,
    )
    MSG_INVALID_SAMPLE_RATE: str = f"The app always works with {INTERNAL_SAMPLE_RATE} Hz"
    MSG_INVALID_APP_MODE: str = "The mode of the app must be {}".format(
        " or ".join(f"'{mode.value}'" for mode in NodeConfigMode)
    )
    MSG_INVALID_GAME_WARNING: str = (
        "The warning about running games can only be on or off (true or false)"
    )
    MSG_FLAG_NOT_BOOL: str = "'{field}' can only be on or off (true or false)"
    MSG_INVALID_PROFILE: str = "The app does not know this setup"
    MSG_PROFILE_FAILED: str = "The setup could not be made"
    MSG_INVALID_DEVICE_INDEX: str = "The number of the microphone cannot be used"
    MSG_INVALID_POSITION_MAP: str = "The places of the cards cannot be read"
    MSG_INVALID_POSITION_ENTRY: str = "The place of a card cannot be read"
    MSG_INVALID_POSITION_COORDS: str = "The place of a card needs two numbers, x and y"
    MSG_INVALID_UI_PAYLOAD: str = "The size of the window cannot be read"
    MSG_INVALID_UI_DIMENSIONS: str = "The width and height of the window must be whole numbers"
    MSG_INVALID_GLOBAL_SECTION: str = "The general settings cannot be read"
    MSG_GLOBAL_FIELD_REJECTED: str = "General setting '{key}': {reason}"
    MSG_INVALID_KEY: str = "The value for '{key}' cannot be used"
    MSG_INVALID_NODE_KEY: str = "The value for '{key}' of the filter '{node}' cannot be used"
    MSG_INVALID_ROUTING_FIELD: str = "A setting of the output devices cannot be used"
    MSG_INVALID_NODES_SECTION: str = "The settings of the filters cannot be read"
    MSG_INVALID_GRAPH_SECTION: str = "The wiring cannot be read"
    MSG_INVALID_LAYOUT_SECTION: str = "The places of the filters cannot be read"
    MSG_INVALID_NODE_ENTRY: str = "The settings of a filter cannot be read"
    MSG_INVALID_ACTIVE_NODES: str = "The list of the filters in use cannot be read"
    MSG_INVALID_EDGES_LIST: str = "The list of the wires cannot be read"
    MSG_INVALID_AUDITION_SECTION: str = "What you listen to cannot be read"
    MSG_INVALID_NODE_PARAM: str = "A filter has a value that cannot be used"
    MSG_MIGRATED_OK: str = "The settings were brought to the current version"
    MSG_MIGRATION_FAILED: str = "The settings could not be brought to the current version"
    MSG_DOCUMENT_PARSED: str = "The settings were read"

