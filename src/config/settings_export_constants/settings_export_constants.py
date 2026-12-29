"""Envelope keys, filename templates, and export diagnostics."""

from typing import ClassVar

from src.dsp_core import NodeIds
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
        NodeIds.SPEECH_GATE: frozenset({SpeechGateParamKeys.MODEL_PATH}),
    }

    MSG_EXPORT_OK: str = "Settings document exported"
    MSG_MISSING_SECTION: str = "A section to export is absent from the settings document"

