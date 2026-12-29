"""Envelope keys, filename templates, and export diagnostics."""

from typing import ClassVar

from src.config.settings_json_keys import SettingsJsonKeys
from src.dsp_core import NodeIds
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.speech_gate import SpeechGateParamKeys


class SettingsExportConstants:
    """Envelope keys, filename templates, and export diagnostics."""

    FILE_STEM: str = "simplyvoice-settings"  # also the fallback name the page uses
    DOCUMENT_KIND: str = "document_kind"
    DOCUMENT_KIND_VALUE: str = FILE_STEM
    EXPORTED_AT_ISO: str = "exported_at_iso"
    SECTIONS: str = "sections"
    FILENAME_TEMPLATE: str = FILE_STEM + "-v{version}-{date}.json"
    FALLBACK_FILENAME: str = f"{FILE_STEM}.json"  # when no dated name can be built
    EXPORT_DATE_FORMAT: str = "%Y%m%d"
    # What an export holds, as the key `sections` of the file and of the answer lists it.
    SECTION_NAMES: tuple[str, ...] = ("global", "nodes", "edges", "positions", "eq_presets")
    # Parameters that name something on this computer only; never exported and never imported.
    LOCAL_PARAMS: ClassVar[dict[str, frozenset[str]]] = {
        NodeIds.INPUT: frozenset({IoNodeParamKeys.DEV}),
        NodeIds.ANC_INPUT: frozenset({IoNodeParamKeys.DEV}),
        NodeIds.AEC: frozenset({AecParamKeys.REF_DEVICE}),
        NodeIds.SPEECH_GATE: frozenset({SpeechGateParamKeys.MODEL_PATH}),
        NodeIds.OUTPUT: frozenset({IoNodeParamKeys.DEST}),
    }
    # The global settings that name a sound device; never exported and never imported, since
    # such a name can hold a person's name and means nothing on another computer.
    LOCAL_GLOBAL_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {
            SettingsJsonKeys.INPUT_DEVICE_NAME,
            SettingsJsonKeys.INPUT_DEVICE_HOST_API,
            SettingsJsonKeys.INPUT_DEVICE_INDEX,
            SettingsJsonKeys.MONITOR_DEVICE_NAME,
            SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
            SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
            SettingsJsonKeys.MIC_ALIAS,
            SettingsJsonKeys.PHONES_ALIAS,
        }
    )

    MSG_EXPORT_OK: str = "Settings document exported"
    MSG_MISSING_SECTION: str = "A section to export is absent from the settings document"

