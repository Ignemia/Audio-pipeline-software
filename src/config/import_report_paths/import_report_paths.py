"""Root report paths for whole-section decisions."""

from src.config.import_report_constants import ImportReportConstants
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_json_keys import SettingsJsonKeys


class ImportReportPaths:
    """Root report paths for whole-section decisions."""

    ROOT: str = ImportReportConstants.ROOT_PATH
    GLOBAL: str = SettingsImportConstants.PATH_GLOBAL
    NODES: str = SettingsImportConstants.PATH_NODES
    GRAPH: str = SettingsImportConstants.PATH_GRAPH
    LAYOUT: str = SettingsImportConstants.PATH_LAYOUT
    UI: str = SettingsImportConstants.PATH_UI
    EQ_PRESETS: str = SettingsImportConstants.PATH_EQ_PRESETS
    AUDITION: str = (
        f"{SettingsImportConstants.PATH_GRAPH}{SettingsImportConstants.PATH_SEPARATOR}"
        f"{SettingsJsonKeys.AUDITION}"
    )
    POSITIONS: str = (
        f"{SettingsImportConstants.PATH_LAYOUT}{SettingsImportConstants.PATH_SEPARATOR}"
        f"{SettingsJsonKeys.NODE_POSITIONS}"
    )

