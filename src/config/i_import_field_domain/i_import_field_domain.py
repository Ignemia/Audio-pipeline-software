"""What an accepted value space of a settings import does with a value."""

from abc import ABC, abstractmethod

from src.config.import_domain_messages import ImportDomainMessages


class IImportFieldDomain(ABC):
    """Parses, bounds and describes the values of one settings field.

    The defaults are those of a space without limits that refuses null.
    """

    @abstractmethod
    def m_parse(self, raw: object) -> object | None:
        """Coerce a raw value into this domain's Python shape; None when wrong."""
        raise NotImplementedError

    @abstractmethod
    def m_describe_expected_type(self) -> str:
        """Return the wording naming the value shape this domain accepts."""
        raise NotImplementedError

    def m_allows_null(self) -> bool:
        """Return True when an explicit null is an accepted value."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_is_numeric(self) -> bool:
        """Return True when continuous clamping applies to this domain."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_is_enumerated(self) -> bool:
        """Return True when membership (not a numeric range) defines the domain."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_bounds(self) -> tuple[float, float] | None:
        """Return the inclusive interval, or None when the domain publishes no bound."""
        try:
            return None
        except Exception:
            return None
        finally:
            pass

    def m_is_in_domain(self, value: object) -> bool:
        """Return True when an already-parsed value sits inside the domain."""
        try:
            return value is not None or self.m_allows_null()
        except Exception:
            return False
        finally:
            pass

    def m_clamp(self, value: object) -> object:
        """Snap a parsed numeric value into the inclusive interval; pass others through."""
        try:
            return value
        except Exception:
            return value
        finally:
            pass

    def m_describe_bounds(self) -> str:
        """Return the short bound description rendered into a clamped or rejected reason."""
        try:
            return ImportDomainMessages.UNBOUNDED_TEMPLATE
        except Exception:
            return ImportDomainMessages.UNBOUNDED_TEMPLATE
        finally:
            pass
