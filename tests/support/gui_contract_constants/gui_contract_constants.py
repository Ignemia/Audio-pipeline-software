"""Files and regex patterns scanned by TestGuiBackendContract."""

from pathlib import Path


class GuiContractConstants:
    """Files and patterns scanned in frontend/webapp/src."""

    WEBAPP_SRC_DIR: Path = Path(__file__).resolve().parents[3] / "frontend" / "webapp" / "src"
    DEFAULTS_TS_REL: str = "constants/pipelineDefaults.ts"
    SCHEMA_FALLBACK_PATTERN: str = r"SETTINGS_SCHEMA_FALLBACK_VERSION\s*=\s*(\d+);"
    SCHEMA_LITERAL_PATTERN: str = r"schema_version:\s*\d+"
    EQ_PRESETS_TS_REL: str = "constants/eqPresetConstants.ts"
    PRESET_NAME_MAX_PATTERN: str = r"PRESET_NAME_MAX\s*=\s*(\d+);"
    SETTINGS_TRANSFER_TS_REL: str = "constants/settingsTransfer.ts"
    EXPORT_FALLBACK_PATTERN: str = r"FALLBACK_FILENAME\s*=\s*'([^']+)';"
    PATH_PATTERN: str = r"""['"`](/api/[A-Za-z0-9_/\-]*)"""
