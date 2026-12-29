"""Response keys, key lists, and the import reason catalog."""

from typing import ClassVar

from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.settings_export_constants import SettingsExportConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import NodeIds
from src.dsp_graph import GraphConstants
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseParamKeys
from src.dsp_nodes.eq import EqParamKeys


class SettingsImportConstants:
    """Response keys, key lists, and the import reason catalog."""

    REPORT: str = "report"
    LIVE_APPLIED: str = "live_applied"
    PERSISTED: str = "persisted"
    HYDRATION: str = "hydration"
    # Why a whole file was refused, for a client that explains it in its own words.
    REFUSAL: str = "refusal"
    REFUSAL_NEWER_SCHEMA: str = "newer_schema"

    EDGE_ARROW: str = " -> "

    KNOWN_ROOT_KEYS: ClassVar[frozenset[str]] = frozenset(
        {
            SettingsJsonKeys.SCHEMA_VERSION,
            SettingsJsonKeys.APP_VERSION,
            SettingsJsonKeys.SAVED_AT_ISO,
            SettingsJsonKeys.GLOBAL,
            SettingsJsonKeys.NODES,
            SettingsJsonKeys.GRAPH,
            SettingsJsonKeys.LAYOUT,
            SettingsJsonKeys.UI,
            SettingsJsonKeys.EQ_PRESETS,
        }
    )
    # A curve and the name of its preset belong together: all are taken over, or none.
    EQ_CURVE_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {*EqPresetLibraryConstants.CURVE_KEYS, SettingsJsonKeys.ACTIVE_PRESET}
    )
    # Parameters an upgrade writes because of an older one: new name to old name, by node.
    UPGRADED_FROM: ClassVar[dict[str, dict[str, str]]] = {
        NodeIds.DENOISE: {DenoiseParamKeys.DEVICE: DenoiseConstants.LEGACY_ADAPTER_KEY},
        NodeIds.EQ: {
            EqParamKeys.CURVE_TYPE: EqParamKeys.GAINS,
            EqParamKeys.SLOPES: EqParamKeys.GAINS,
            EqParamKeys.SLOPE_MANUAL: EqParamKeys.GAINS,
        },
    }
    ENVELOPE_KEYS: ClassVar[frozenset[str]] = frozenset(
        {
            SettingsExportConstants.DOCUMENT_KIND,
            SettingsExportConstants.EXPORTED_AT_ISO,
            SettingsExportConstants.SECTIONS,
        }
    )

    MSG_IMPORT_OK: str = "The settings were imported"
    MSG_IMPORT_EMPTY: str = "The file has no settings to import"
    MSG_VERSION_ABSENT: str = (
        "The file does not say which version it is from, so it was read as a new one"
    )
    MSG_VERSION_UNPARSABLE: str = (
        "The version in the file cannot be read, so the file was read as a new one"
    )
    MSG_VERSION_FUTURE: str = f"{SettingsSchemaConstants.MSG_FUTURE_SCHEMA_VERSION} and was refused"
    MSG_VERSION_CHECK_FAILED: str = "The version of the file could not be checked"
    MSG_MIGRATED: str = (
        "The file is from an older version ({version}) and was brought to version {current}"
    )
    MSG_MIGRATION_SKIPPED: str = "it was read as a new file instead"
    MSG_APPLIED: str = "The value of the file is used now"
    MSG_CLAMPED: str = "Too {direction}. Allowed is {bounds}, so the nearest value is used"
    MSG_COERCED: str = "The number was written as text in the file"
    MSG_BAD_TYPE: str = "{expected}, so the current value stays"
    MSG_ENUM_REJECTED: str = "Allowed is {bounds}, so the current value stays"
    MSG_NULL_REJECTED: str = "The file has no value here, so the current value stays"
    MSG_EQ_CURVE_REFUSED: str = (
        "The equalizer curve in the file cannot be used; kept the current curve and preset"
    )
    MSG_EQ_PRESET_WITHOUT_CURVE: str = (
        "The file names an equalizer preset without its curve; kept the current preset"
    )
    MSG_SECTION_FAILED: str = "This part of the file could not be used, so the current values stay"
    MSG_UNKNOWN_KEY: str = "The app does not know this setting, so it was left out"
    MSG_NODE_UNRECOGNISED: str = f"{GraphConstants.MSG_NODE_NOT_FOUND}, so it was left out"
    MSG_INVALID_GLOBAL_SECTION: str = SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION
    MSG_INVALID_NODES_SECTION: str = SettingsSchemaConstants.MSG_INVALID_NODES_SECTION
    MSG_INVALID_NODE_ENTRY: str = SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY
    MSG_INVALID_GRAPH_SECTION: str = SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION
    MSG_INVALID_LAYOUT_SECTION: str = SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION
    MSG_INVALID_PARAMS_SECTION: str = "The values of this filter cannot be read"
    MSG_INVALID_ACTIVE_NODES: str = SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES
    MSG_INVALID_EDGES_LIST: str = SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
    MSG_INVALID_EDGE_ENTRY: str = "This wire cannot be read"
    MSG_INVALID_POSITION_MAP: str = SettingsSchemaConstants.MSG_INVALID_POSITION_MAP
    MSG_INVALID_POSITION_ENTRY: str = SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY
    MSG_INVALID_POSITION_COORDS: str = SettingsSchemaConstants.MSG_INVALID_POSITION_COORDS
    MSG_EDGE_NODE_UNKNOWN: str = (
        "This wire goes to a filter that the app does not know, so it was left out"
    )
    MSG_EDGE_DUPLICATE: str = "The file lists this connection twice; the repeat was dropped"
    MSG_NODE_LOCKED: str = "This filter is not available yet; it was left out"
    MSG_EDGE_NODE_INACTIVE: str = (
        "This wire goes to a filter that is not in use, so it was left out"
    )
    MSG_NODES_WITHOUT_EDGES: str = (
        "The file changes the filters but not their wiring, which would cut off the sound; "
        "kept the current filters and wiring"
    )
    MSG_EDGES_CUT_OFF: str = (
        "Without the refused connections no sound would reach the output; "
        "kept the current filters and wiring"
    )
    MSG_EQ_OWN_PRESET_MISSING: str = (
        "The equalizer names a preset of your own that is not in the list; "
        "its curve stays as Custom"
    )
    MSG_SKIPPED_UI_SECTION: str = "The window keeps its size; only the audio settings are imported"
    MSG_SKIPPED_AUDITION: str = "What you listen to is not imported"
    MSG_SKIPPED_REMOVED_PARAM: str = "This setting no longer exists; it is not needed"
    MSG_SKIPPED_LOCAL_PARAM: str = (
        "Names a file or a sound device of another computer; this computer keeps its own"
    )
    MSG_SKIPPED_METADATA: str = "This only describes the file, so it is not imported"
    MSG_ROOT_NOT_OBJECT: str = SettingsSchemaConstants.MSG_INVALID_ROOT
    MSG_LIVE_REJECTED: str = "The audio did not take the imported settings, so nothing was changed"
    MSG_LIVE_FAILED: str = "The audio could not take over the imported settings"
    MSG_PERSIST_FAILED: str = "The imported settings are in use, but they could not be saved"

