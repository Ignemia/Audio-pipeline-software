"""Immutable record of one examined settings path with its before and after values."""

from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_json_keys import ImportReportJsonKeys


class SettingsImportEntry:
    """Immutable record of one examined settings path with its before and after values."""

    def __init__(
        self,
        path: str,
        action: ImportAction,
        from_value: object = None,
        to_value: object = None,
        reason: str = "",
    ) -> None:
        """Initialize settings import report entry."""
        try:
            self.__m_path: str = path
            self.__m_action: ImportAction = action
            self.__m_from_value: object = from_value
            self.__m_to_value: object = to_value
            self.__m_reason: str = reason
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsImportEntry") from exc
        finally:
            pass

    def m_get_action(self) -> ImportAction:
        """Return the recorded disposition."""
        try:
            return self.__m_action
        except Exception:
            return ImportAction.REJECTED
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize the entry for the REST report payload."""
        try:
            return {
                ImportReportJsonKeys.PATH: self.__m_path,
                ImportReportJsonKeys.ACTION: self.__m_action.value,
                ImportReportJsonKeys.FROM: self.__m_from_value,
                ImportReportJsonKeys.TO: self.__m_to_value,
                ImportReportJsonKeys.REASON: self.__m_reason,
            }
        except Exception:
            return {}
        finally:
            pass

