"""Response keys, key lists, and the import reason catalog."""

from typing import ClassVar

from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.settings_export_constants import SettingsExportConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import NodeIds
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

    MSG_IMPORT_OK: str = "Settings document imported"
    MSG_IMPORT_EMPTY: str = "The settings file contained no importable field"
    MSG_VERSION_ABSENT: str = (
        "File has no schema_version: parsed at the current version with field-level best effort"
    )
    MSG_VERSION_UNPARSABLE: str = (
        "File schema_version is not a whole number: parsed at the current version"
    )
    MSG_VERSION_FUTURE: str = f"{SettingsSchemaConstants.MSG_FUTURE_SCHEMA_VERSION} and was refused"
    MSG_VERSION_CHECK_FAILED: str = "The schema version of the file could not be checked"
    MSG_MIGRATED: str = "File schema v{version} was upgraded to v{current} before merging"
    MSG_MIGRATION_SKIPPED: str = "merged at the current version instead"
    MSG_APPLIED: str = "Applied over the current value"
    MSG_CLAMPED: str = "Value {direction} {bounds}; snapped to the nearest legal value"
    MSG_COERCED: str = "Numeric text in the file was coerced to a number"
    MSG_BAD_TYPE: str = "{expected}; kept the current value"
    MSG_ENUM_REJECTED: str = "Expected {bounds}; kept the current value"
    MSG_NULL_REJECTED: str = "Expected a value, not null; kept the current value"
    MSG_EQ_CURVE_REFUSED: str = (
        "The equalizer curve in the file cannot be used; kept the current curve and preset"
    )
    MSG_EQ_PRESET_WITHOUT_CURVE: str = (
        "The file names an equalizer preset without its curve; kept the current preset"
    )
    MSG_SECTION_FAILED: str = "This part could not be merged; kept the current values"
    MSG_UNKNOWN_KEY: str = "Unrecognised key for this target; nothing was written"
    MSG_NODE_UNRECOGNISED: str = "Unrecognised node identifier for this build; nothing was created"
    MSG_INVALID_GLOBAL_SECTION: str = SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION
    MSG_INVALID_NODES_SECTION: str = SettingsSchemaConstants.MSG_INVALID_NODES_SECTION
    MSG_INVALID_NODE_ENTRY: str = SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY
    MSG_INVALID_GRAPH_SECTION: str = SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION
    MSG_INVALID_LAYOUT_SECTION: str = SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION
    MSG_INVALID_PARAMS_SECTION: str = "Field 'params' must be an object of parameter values"
    MSG_INVALID_ACTIVE_NODES: str = SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES
    MSG_INVALID_EDGES_LIST: str = SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
    MSG_INVALID_EDGE_ENTRY: str = "Each edge entry must be an object"
    MSG_INVALID_POSITION_MAP: str = SettingsSchemaConstants.MSG_INVALID_POSITION_MAP
    MSG_INVALID_POSITION_ENTRY: str = SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY
    MSG_INVALID_POSITION_COORDS: str = SettingsSchemaConstants.MSG_INVALID_POSITION_COORDS
    MSG_EDGE_NODE_UNKNOWN: str = "Edge references an unrecognised node; the edge was dropped"
    MSG_EDGE_DUPLICATE: str = "The file lists this connection twice; the repeat was dropped"
    MSG_NODE_LOCKED: str = "This filter is not implemented yet; it was left out"
    MSG_EDGE_NODE_INACTIVE: str = "Edge references a node that is not on the canvas; dropped"
    MSG_NODES_WITHOUT_EDGES: str = (
        "The file changes the nodes but not their wiring, which would cut off the sound; "
        "kept the current nodes and wiring"
    )
    MSG_EDGES_CUT_OFF: str = (
        "Without the refused connections no sound would reach the output; "
        "kept the current nodes and wiring"
    )
    MSG_EQ_OWN_PRESET_MISSING: str = (
        "The equalizer names a preset of your own that is not in the list; "
        "its curve stays as Custom"
    )
    MSG_SKIPPED_UI_SECTION: str = "Exports are audio-only; window state is never imported"
    MSG_SKIPPED_AUDITION: str = "Monitor routing is transient session state and is never imported"
    MSG_SKIPPED_REMOVED_PARAM: str = "This setting no longer exists; it is not needed"
    MSG_SKIPPED_BLANK: str = "Left blank; this computer keeps its own"
    MSG_SKIPPED_LOCAL_PARAM: str = (
        "Names a file on the computer the settings come from; this computer keeps its own"
    )
    MSG_SKIPPED_METADATA: str = "Document envelope metadata is informational and is not imported"
    MSG_ROOT_NOT_OBJECT: str = SettingsSchemaConstants.MSG_INVALID_ROOT
    MSG_LIVE_REJECTED: str = "Live audio runtime refused the imported settings; nothing persisted"
    MSG_LIVE_FAILED: str = "The audio could not take over the imported settings"
    MSG_PERSIST_FAILED: str = "Imported settings could not be written to local storage"

