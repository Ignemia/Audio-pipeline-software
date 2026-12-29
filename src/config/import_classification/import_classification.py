"""Outcome of classifying one raw value against its domain, with its report wording."""

from src.config.import_report_constants.enums import ImportAction


class ImportClassification:
    """Outcome of classifying one raw value against its domain, with its report wording."""

    def __init__(
        self,
        accepted: bool,
        value: object = None,
        action: ImportAction = ImportAction.REJECTED,
        reason: str = "",
    ) -> None:
        """Initialize field import classification outcome."""
        try:
            self.__m_accepted: bool = accepted
            self.__m_value: object = value
            self.__m_action: ImportAction = action
            self.__m_reason: str = reason
        except Exception as exc:
            raise ValueError("Failed to initialize ImportClassification") from exc
        finally:
            pass

    def m_is_accepted(self) -> bool:
        """Return True when the caller may write the value into the merged document."""
        try:
            return self.__m_accepted
        except Exception:
            return False
        finally:
            pass

    def m_get_value(self) -> object:
        """Return the value to write (already clamped or coerced into the domain)."""
        try:
            return self.__m_value
        except Exception:
            return None
        finally:
            pass

    def m_get_action(self) -> ImportAction:
        """Return the disposition to record for this field."""
        try:
            return self.__m_action
        except Exception:
            return ImportAction.REJECTED
        finally:
            pass

    def m_get_reason(self) -> str:
        """Return the wording explaining the disposition."""
        try:
            return self.__m_reason
        except Exception:
            return ""
        finally:
            pass

