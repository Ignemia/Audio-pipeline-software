"""A text, free or of a given shape."""

import re

from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_domain_messages import ImportDomainMessages


class TextDomain(IImportFieldDomain):
    """Accepts text; a pattern narrows it to texts that match it whole."""

    def __init__(self, allows_none: bool = False, pattern: str = "") -> None:
        """Keep the rules; an empty pattern accepts any text."""
        try:
            self.__m_allows_none: bool = allows_none
            self.__m_pattern: str = pattern
        except Exception as exc:
            raise ValueError("Failed to initialize TextDomain") from exc
        finally:
            pass

    def m_parse(self, raw: object) -> object | None:
        """Return the text without outer blanks when the domain accepts it."""
        try:
            if not isinstance(raw, str):
                return None
            text = raw.strip()
            if self.__m_pattern and not re.fullmatch(self.__m_pattern, text):
                return None
            return text
        except Exception:
            return None
        finally:
            pass

    def m_describe_expected_type(self) -> str:
        """Ask for a text, or for one of the supported values when a pattern limits it."""
        try:
            if self.__m_pattern:
                return ImportDomainMessages.ENUM_EXPECTED
            return ImportDomainMessages.STRING_EXPECTED
        except Exception:
            return ImportDomainMessages.STRING_EXPECTED
        finally:
            pass

    def m_allows_null(self) -> bool:
        """Return True when an explicit null is an accepted value."""
        try:
            return self.__m_allows_none
        except Exception:
            return False
        finally:
            pass
