"""Immutable record of one examined settings path with its before and after values."""

from src.config.import_report_constants import ImportReportConstants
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

    def m_get_path(self) -> str:
        """Return the dotted settings path this entry describes."""
        try:
            return self.__m_path
        except Exception:
            return ""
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

    def m_get_from_value(self) -> object:
        """Return the value as found in the imported file."""
        try:
            return self.__m_from_value
        except Exception:
            return None
        finally:
            pass

    def m_get_to_value(self) -> object:
        """Return the value merged into the document, or None when nothing was written."""
        try:
            return self.__m_to_value
        except Exception:
            return None
        finally:
            pass

    def m_get_reason(self) -> str:
        """Return the human-readable reason for the disposition."""
        try:
            return self.__m_reason
        except Exception:
            return ""
        finally:
            pass

    def m_get_group_key(self) -> str:
        """Return the first two dotted segments used to roll entries up per node."""
        try:
            return ImportReportConstants.PATH_SEPARATOR.join(
                self.__m_path.split(ImportReportConstants.PATH_SEPARATOR)[:2]
            )
        except Exception:
            return ""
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

