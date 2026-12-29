"""True or false."""

from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_domain_messages import ImportDomainMessages


class BooleanDomain(IImportFieldDomain):
    """Accepts a bool only, so 1 and 'true' are rejected."""

    def m_parse(self, raw: object) -> object | None:
        """Return the value when it is a bool, or None."""
        try:
            return raw if isinstance(raw, bool) else None
        except Exception:
            return None
        finally:
            pass

    def m_describe_expected_type(self) -> str:
        """Ask for true or false."""
        try:
            return ImportDomainMessages.BOOLEAN_EXPECTED
        except Exception:
            return ImportDomainMessages.BOOLEAN_EXPECTED
        finally:
            pass
