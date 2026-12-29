"""Immutable description of one accepted value space with parse, bound, and clamp."""

import math
import re
from enum import Enum

from src.config.import_domain_messages import ImportDomainMessages
from src.config.import_field_domain.enums import ImportFieldKind
from src.config.numeric_clamp_helper import NumericClampHelper


class ImportFieldDomain:
    """Immutable description of one accepted value space with parse, bound, and clamp behaviour."""

    def __init__(
        self,
        kind: ImportFieldKind,
        minimum: float | None = None,
        maximum: float | None = None,
        members: tuple[object, ...] = (),
        allows_none: bool = False,
        pattern: str = "",
    ) -> None:
        """Keep the limits; an empty pattern accepts any text."""
        try:
            self.__m_kind: ImportFieldKind = kind
            self.__m_minimum: float | None = minimum
            self.__m_maximum: float | None = maximum
            self.__m_members: tuple[object, ...] = tuple(members)
            self.__m_allows_none: bool = allows_none
            self.__m_pattern: str = pattern
        except Exception as exc:
            raise ValueError("Failed to initialize ImportFieldDomain") from exc
        finally:
            pass

    @staticmethod
    def s_FloatRange(
        minimum: float | None = None,
        maximum: float | None = None,
    ) -> "ImportFieldDomain":
        """Build an inclusive continuous interval (unbounded on a side left as None)."""
        try:
            return ImportFieldDomain(
                kind=ImportFieldKind.FLOAT_RANGE,
                minimum=minimum,
                maximum=maximum,
            )
        except Exception as exc:
            raise RuntimeError("Failed to construct float range domain") from exc
        finally:
            pass

    @staticmethod
    def s_IntRange(
        minimum: int | None = None,
        maximum: int | None = None,
        allows_none: bool = False,
    ) -> "ImportFieldDomain":
        """Build an inclusive integer interval."""
        try:
            return ImportFieldDomain(
                kind=ImportFieldKind.INT_RANGE,
                minimum=float(minimum) if minimum is not None else None,
                maximum=float(maximum) if maximum is not None else None,
                allows_none=allows_none,
            )
        except Exception as exc:
            raise RuntimeError("Failed to construct int range domain") from exc
        finally:
            pass

    @staticmethod
    def s_Boolean() -> "ImportFieldDomain":
        """Build a strict boolean domain (bool-only, so 1 and 'true' are rejected)."""
        try:
            return ImportFieldDomain(kind=ImportFieldKind.BOOL)
        except Exception as exc:
            raise RuntimeError("Failed to construct boolean domain") from exc
        finally:
            pass

    @staticmethod
    def s_Text(allows_none: bool = False, pattern: str = "") -> "ImportFieldDomain":
        """Build a text domain; it can allow null, or only text that matches a pattern whole."""
        try:
            return ImportFieldDomain(
                kind=ImportFieldKind.STRING, allows_none=allows_none, pattern=pattern
            )
        except Exception as exc:
            raise RuntimeError("Failed to construct text domain") from exc
        finally:
            pass

    @staticmethod
    def s_NumberList() -> "ImportFieldDomain":
        """Build a list-of-finite-numbers domain (EQ band arrays)."""
        try:
            return ImportFieldDomain(kind=ImportFieldKind.NUMBER_LIST)
        except Exception as exc:
            raise RuntimeError("Failed to construct number list domain") from exc
        finally:
            pass

    @staticmethod
    def s_TextList() -> "ImportFieldDomain":
        """Build a list-of-strings domain (user-flagged virtual input names); may be empty."""
        try:
            return ImportFieldDomain(kind=ImportFieldKind.TEXT_LIST)
        except Exception as exc:
            raise RuntimeError("Failed to construct text list domain") from exc
        finally:
            pass

    @staticmethod
    def s_Enumerated(members: tuple[object, ...]) -> "ImportFieldDomain":
        """Build a discrete domain that rejects anything outside its member set."""
        try:
            return ImportFieldDomain(kind=ImportFieldKind.ENUM, members=members)
        except Exception as exc:
            raise RuntimeError("Failed to construct enumerated domain") from exc
        finally:
            pass

    @staticmethod
    def s_OfEnum(enum_class: type[Enum]) -> "ImportFieldDomain":
        """Build a discrete domain whose members ARE the owning Enum's values."""
        try:
            return ImportFieldDomain.s_Enumerated(tuple(member.value for member in enum_class))
        except Exception as exc:
            raise RuntimeError("Failed to construct domain from Enum") from exc
        finally:
            pass

    @staticmethod
    def s_FromDefaultValue(default: object) -> "ImportFieldDomain | None":
        """Derive a type-only domain from a factory default value (passthrough stub nodes)."""
        try:
            if isinstance(default, bool):
                return ImportFieldDomain.s_Boolean()
            if isinstance(default, (int, float)):
                return ImportFieldDomain.s_FloatRange()
            if isinstance(default, str):
                return ImportFieldDomain.s_Text()
            if isinstance(default, (list, tuple)):
                return ImportFieldDomain.s_NumberList()
            return None
        except Exception:
            return None
        finally:
            pass

    def m_get_kind(self) -> ImportFieldKind:
        """Return the value shape this domain accepts."""
        try:
            return self.__m_kind
        except Exception:
            return ImportFieldKind.STRING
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
        """Return True when continuous clamping applies to this domain."""
        try:
            return self.__m_kind in (ImportFieldKind.FLOAT_RANGE, ImportFieldKind.INT_RANGE)
        except Exception:
            return False
        finally:
            pass

    def m_is_discrete(self) -> bool:
        """Return True when out-of-domain values must be rejected instead of snapped."""
        try:
            return self.__m_kind in (
                ImportFieldKind.BOOL,
                ImportFieldKind.ENUM,
                ImportFieldKind.STRING,
                ImportFieldKind.NUMBER_LIST,
                ImportFieldKind.TEXT_LIST,
            )
        except Exception:
            return True
        finally:
            pass

    def m_is_enumerated(self) -> bool:
        """Return True when membership (not a numeric range) defines the domain."""
        try:
            return self.__m_kind == ImportFieldKind.ENUM
        except Exception:
            return False
        finally:
            pass

    def m_get_bounds(self) -> tuple[float, float] | None:
        """Return the inclusive interval, or None when the domain publishes no bound."""
        try:
            if not self.m_is_numeric():
                return None
            if self.__m_minimum is None or self.__m_maximum is None:
                return None
            return (self.__m_minimum, self.__m_maximum)
        except Exception:
            return None
        finally:
            pass

    def m_parse(self, raw: object) -> object | None:
        """Coerce a raw value into this domain's Python shape; None when wrong."""
        try:
            if raw is None:
                return None
            if self.__m_kind == ImportFieldKind.BOOL:
                return raw if isinstance(raw, bool) else None
            if self.__m_kind == ImportFieldKind.INT_RANGE:
                return NumericClampHelper.s_ParseInt(raw)
            if self.__m_kind == ImportFieldKind.FLOAT_RANGE:
                return NumericClampHelper.s_ParseFloat(raw)
            if self.__m_kind == ImportFieldKind.STRING:
                return self.__m_parse_text(raw)
            if self.__m_kind == ImportFieldKind.NUMBER_LIST:
                return self.__m_parse_number_list(raw)
            if self.__m_kind == ImportFieldKind.TEXT_LIST:
                return self.__m_parse_text_list(raw)
            return self.__m_parse_member(raw)
        except Exception:
            return None
        finally:
            pass

    def __m_parse_text(self, raw: object) -> str | None:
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

    def __m_parse_number_list(self, raw: object) -> list[float] | None:
        """Parse a homogeneous finite-number list, refusing any non-numeric element."""
        try:
            if not isinstance(raw, (list, tuple)) or not raw:
                return None
            values: list[float] = []
            for item in raw:
                parsed = NumericClampHelper.s_ParseFloat(item)
                if parsed is None:
                    return None
                values.append(parsed)
            return values
        except Exception:
            return None
        finally:
            pass

    def __m_parse_text_list(self, raw: object) -> list[str] | None:
        """Parse a list of strings (empty allowed), refusing any non-string element."""
        try:
            if not isinstance(raw, (list, tuple)):
                return None
            values: list[str] = []
            for item in raw:
                if not isinstance(item, str):
                    return None
                values.append(item.strip())
            return values
        except Exception:
            return None
        finally:
            pass

    def __m_parse_member(self, raw: object) -> object | None:
        """Match an enumerated member and return its canonical value."""
        try:
            if not self.__m_members:
                return None
            if all(isinstance(member, str) for member in self.__m_members):
                if not isinstance(raw, str):
                    return None
                norm = raw.strip().lower()
                for member in self.__m_members:
                    if str(member).lower() == norm:
                        return member
                return None
            parsed = NumericClampHelper.s_ParseInt(raw)
            if parsed is None:
                return None
            for member in self.__m_members:
                if isinstance(member, int) and member == parsed:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

    def m_is_in_domain(self, value: object) -> bool:
        """Return True when an already-parsed value sits inside the domain."""
        try:
            if value is None:
                return self.__m_allows_none
            if (
                not self.m_is_numeric()
                or not isinstance(value, (int, float))
                or isinstance(value, bool)
            ):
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
        """Snap a parsed numeric value into the inclusive interval; pass others through."""
        try:
            unlimited = self.__m_minimum is None and self.__m_maximum is None
            if unlimited or not self.m_is_numeric():
                return value
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                return value
            lower = -math.inf if self.__m_minimum is None else self.__m_minimum
            upper = math.inf if self.__m_maximum is None else self.__m_maximum
            clamped = NumericClampHelper.s_ClampFloat(float(value), lower, upper)
            return int(clamped) if self.__m_kind == ImportFieldKind.INT_RANGE else clamped
        except Exception:
            return value
        finally:
            pass

    def m_describe_bounds(self) -> str:
        """Return the short bound description rendered into a clamped or rejected reason."""
        try:
            bounds = self.m_get_bounds()
            if bounds is not None:
                minimum, maximum = bounds
                return ImportDomainMessages.BOUNDS_TEMPLATE.format(
                    minimum=minimum, maximum=maximum
                )
            if self.__m_kind == ImportFieldKind.ENUM:
                return ImportDomainMessages.MEMBER_JOINER.join(
                    str(member) for member in self.__m_members
                )
            return ImportDomainMessages.UNBOUNDED_TEMPLATE
        except Exception:
            return ImportDomainMessages.UNBOUNDED_TEMPLATE
        finally:
            pass

    def m_describe_expected_type(self) -> str:
        """Return the wording naming the value shape this domain accepts."""
        try:
            if self.__m_kind == ImportFieldKind.FLOAT_RANGE:
                return ImportDomainMessages.NUMERIC_EXPECTED
            if self.__m_kind == ImportFieldKind.INT_RANGE:
                return ImportDomainMessages.INTEGER_EXPECTED
            if self.__m_kind == ImportFieldKind.BOOL:
                return ImportDomainMessages.BOOLEAN_EXPECTED
            if self.__m_kind == ImportFieldKind.STRING and not self.__m_pattern:
                return ImportDomainMessages.STRING_EXPECTED
            if self.__m_kind == ImportFieldKind.NUMBER_LIST:
                return ImportDomainMessages.LIST_EXPECTED
            if self.__m_kind == ImportFieldKind.TEXT_LIST:
                return ImportDomainMessages.TEXT_LIST_EXPECTED
            return ImportDomainMessages.ENUM_EXPECTED
        except Exception:
            return ImportDomainMessages.STRING_EXPECTED
        finally:
            pass
