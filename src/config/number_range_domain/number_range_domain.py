"""A number inside an inclusive interval, whole or not."""

import math

from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_domain_messages import ImportDomainMessages
from src.config.numeric_clamp_helper import NumericClampHelper


class NumberRangeDomain(IImportFieldDomain):
    """Accepts numbers and clamps them; a limit left as None is no limit on that side."""

    def __init__(
        self,
        minimum: float | None = None,
        maximum: float | None = None,
        whole: bool = False,
        allows_none: bool = False,
    ) -> None:
        """Keep the limits; whole numbers are read and clamped as int."""
        try:
            self.__m_minimum: float | None = minimum
            self.__m_maximum: float | None = maximum
            self.__m_whole: bool = whole
            self.__m_allows_none: bool = allows_none
        except Exception as exc:
            raise ValueError("Failed to initialize NumberRangeDomain") from exc
        finally:
            pass

    def m_parse(self, raw: object) -> object | None:
        """Return the number in a value, or None."""
        try:
            if raw is None:
                return None
            if self.__m_whole:
                return NumericClampHelper.s_ParseInt(raw)
            return NumericClampHelper.s_ParseFloat(raw)
        except Exception:
            return None
        finally:
            pass

    def m_describe_expected_type(self) -> str:
        """Ask for a number, or for a whole one."""
        try:
            if self.__m_whole:
                return ImportDomainMessages.INTEGER_EXPECTED
            return ImportDomainMessages.NUMERIC_EXPECTED
        except Exception:
            return ImportDomainMessages.NUMERIC_EXPECTED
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

    def m_is_numeric(self) -> bool:
        """Return True: numbers are clamped."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_get_bounds(self) -> tuple[float, float] | None:
        """Return the inclusive interval, or None when a side has no limit."""
        try:
            if self.__m_minimum is None or self.__m_maximum is None:
                return None
            return (self.__m_minimum, self.__m_maximum)
        except Exception:
            return None
        finally:
            pass

    def m_is_in_domain(self, value: object) -> bool:
        """Return True when an already-parsed value sits inside the interval."""
        try:
            if value is None:
                return self.__m_allows_none
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                return True
            # A limit left as None is no limit on that side only.
            if self.__m_minimum is not None and float(value) < self.__m_minimum:
                return False
            return self.__m_maximum is None or float(value) <= self.__m_maximum
        except Exception:
            return False
        finally:
            pass

    def m_clamp(self, value: object) -> object:
        """Snap a parsed number into the inclusive interval; pass others through."""
        try:
            if self.__m_minimum is None and self.__m_maximum is None:
                return value
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                return value
            lower = -math.inf if self.__m_minimum is None else self.__m_minimum
            upper = math.inf if self.__m_maximum is None else self.__m_maximum
            clamped = NumericClampHelper.s_ClampFloat(float(value), lower, upper)
            return int(clamped) if self.__m_whole else clamped
        except Exception:
            return value
        finally:
            pass

    def m_describe_bounds(self) -> str:
        """Return the interval as it is shown in a report reason."""
        try:
            bounds = self.__m_get_bounds()
            if bounds is None:
                return ImportDomainMessages.UNBOUNDED_TEMPLATE
            minimum, maximum = bounds
            return ImportDomainMessages.BOUNDS_TEMPLATE.format(minimum=minimum, maximum=maximum)
        except Exception:
            return ImportDomainMessages.UNBOUNDED_TEMPLATE
        finally:
            pass
