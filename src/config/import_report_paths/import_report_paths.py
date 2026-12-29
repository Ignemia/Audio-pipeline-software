"""Report paths: the sections of a settings file and the entries inside them."""

from src.config.import_report_constants import ImportReportConstants
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_json_keys import SettingsJsonKeys


class ImportReportPaths:
    """Report paths: the sections of a settings file and the entries inside them."""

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

    @staticmethod
    def s_Join(parent: str, child: str) -> str:
        """Build a dotted report path segment."""
        try:
            return f"{parent}{SettingsImportConstants.PATH_SEPARATOR}{child}"
        except Exception:
            return child
        finally:
            pass

    @staticmethod
    def s_Index(parent: str, index: int) -> str:
        """Build an array report path such as 'graph.edges[3]'."""
        try:
            return (
                f"{parent}{SettingsImportConstants.INDEX_OPEN}{index}"
                f"{SettingsImportConstants.INDEX_CLOSE}"
            )
        except Exception:
            return parent
        finally:
            pass
