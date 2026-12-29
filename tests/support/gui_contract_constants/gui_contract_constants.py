"""Files and regex patterns scanned by TestGuiBackendContract."""

from pathlib import Path


class GuiContractConstants:
    """Files and patterns scanned in frontend/webapp/src."""

    WEBAPP_SRC_DIR: Path = Path(__file__).resolve().parents[3] / "frontend" / "webapp" / "src"
    API_SAMPLES_FILE: Path = WEBAPP_SRC_DIR.parent / "tests" / "apiSamples.json"
    DEFAULTS_TS_REL: str = "constants/pipelineDefaults.ts"
    SCHEMA_FALLBACK_PATTERN: str = r"SETTINGS_SCHEMA_FALLBACK_VERSION\s*=\s*(\d+);"
    SCHEMA_LITERAL_PATTERN: str = r"schema_version:\s*\d+"
    EQ_PRESETS_TS_REL: str = "constants/eqPresetConstants.ts"
    PRESET_NAME_MAX_PATTERN: str = r"PRESET_NAME_MAX\s*=\s*(\d+);"
    SETTINGS_TRANSFER_TS_REL: str = "constants/settingsTransfer.ts"
    EXPORT_FALLBACK_PATTERN: str = r"FALLBACK_FILENAME\s*=\s*'([^']+)';"
    FLAT_PRESET_PATTERN: str = r"FLAT_PRESET_ID\s*=\s*'([^']*)';"
    OWN_PREFIX_PATTERN: str = r"OWN_PRESET_PREFIX\s*=\s*'([^']*)';"
    KEY_SEPARATOR_PATTERN: str = r"PRESET_KEY_SEPARATOR\s*=\s*'([^']*)';"
    CUSTOM_NAME_PATTERN: str = r"custom:\s*'([^']*)',"
    SECTION_LABELS_PATTERN: str = r"SECTION_LABELS:[^=]*=\s*\{(.*?)\};"
    OBJECT_KEY_PATTERN: str = r"(?m)^\s*([A-Za-z_$][\w$]*):"
    PATH_PATTERN: str = r"""['"`](/api/[A-Za-z0-9_/\-]*)"""
