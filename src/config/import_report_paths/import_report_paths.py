"""Report paths: the sections of a settings file and the entries inside them."""

from src.config.import_report_constants import ImportReportConstants
from src.config.settings_json_keys import SettingsJsonKeys


class ImportReportPaths:
    """Report paths: the sections of a settings file and the entries inside them."""

    SEPARATOR: str = "."
    INDEX_OPEN: str = "["
    INDEX_CLOSE: str = "]"
    ROOT: str = ImportReportConstants.ROOT_PATH
    GLOBAL: str = SettingsJsonKeys.GLOBAL
    NODES: str = SettingsJsonKeys.NODES
    GRAPH: str = SettingsJsonKeys.GRAPH
    LAYOUT: str = SettingsJsonKeys.LAYOUT
    UI: str = SettingsJsonKeys.UI
    EQ_PRESETS: str = SettingsJsonKeys.EQ_PRESETS
    LIVE: str = "live"
    PERSIST: str = "persist"
    AUDITION: str = f"{SettingsJsonKeys.GRAPH}{SEPARATOR}{SettingsJsonKeys.AUDITION}"
    POSITIONS: str = f"{SettingsJsonKeys.LAYOUT}{SEPARATOR}{SettingsJsonKeys.NODE_POSITIONS}"

    @staticmethod
    def s_Join(parent: str, child: str) -> str:
        """Build a dotted report path segment."""
        try:
            return f"{parent}{ImportReportPaths.SEPARATOR}{child}"
        except Exception:
            return child
        finally:
            pass

    @staticmethod
    def s_Index(parent: str, index: int) -> str:
        """Build an array report path such as 'graph.edges[3]'."""
        try:
            return (
                f"{parent}{ImportReportPaths.INDEX_OPEN}{index}"
                f"{ImportReportPaths.INDEX_CLOSE}"
            )
        except Exception:
            return parent
        finally:
            pass
