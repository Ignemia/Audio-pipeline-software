"""Builds the accepted value spaces that the settings tables name."""

from enum import Enum

from src.config.boolean_domain import BooleanDomain
from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_domain_messages import ImportDomainMessages
from src.config.list_domain import ListDomain
from src.config.member_domain import MemberDomain
from src.config.number_range_domain import NumberRangeDomain
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.text_domain import TextDomain


class ImportFieldDomain:
    """Builds one accepted value space for each shape a settings value can have."""

    @staticmethod
    def s_FloatRange(
        minimum: float | None = None,
        maximum: float | None = None,
    ) -> IImportFieldDomain:
        """Build an inclusive continuous interval (unbounded on a side left as None)."""
        try:
            return NumberRangeDomain(minimum=minimum, maximum=maximum)
        except Exception as exc:
            raise RuntimeError("Failed to construct float range domain") from exc
        finally:
            pass

    @staticmethod
    def s_IntRange(
        minimum: int | None = None,
        maximum: int | None = None,
        allows_none: bool = False,
    ) -> IImportFieldDomain:
        """Build an inclusive integer interval."""
        try:
            return NumberRangeDomain(
                minimum=float(minimum) if minimum is not None else None,
                maximum=float(maximum) if maximum is not None else None,
                whole=True,
                allows_none=allows_none,
            )
        except Exception as exc:
            raise RuntimeError("Failed to construct int range domain") from exc
        finally:
            pass

    @staticmethod
    def s_Boolean() -> IImportFieldDomain:
        """Build a strict boolean domain (bool-only, so 1 and 'true' are rejected)."""
        try:
            return BooleanDomain()
        except Exception as exc:
            raise RuntimeError("Failed to construct boolean domain") from exc
        finally:
            pass

    @staticmethod
    def s_Text(allows_none: bool = False, pattern: str = "") -> IImportFieldDomain:
        """Build a text domain; it can allow null, or only text that matches a pattern whole."""
        try:
            return TextDomain(allows_none=allows_none, pattern=pattern)
        except Exception as exc:
            raise RuntimeError("Failed to construct text domain") from exc
        finally:
            pass

    @staticmethod
    def s_NumberList() -> IImportFieldDomain:
        """Build a list-of-finite-numbers domain (EQ band arrays)."""
        try:
            return ListDomain(
                NumericClampHelper.s_ParseFloat,
                ImportDomainMessages.LIST_EXPECTED,
                may_be_empty=False,
            )
        except Exception as exc:
            raise RuntimeError("Failed to construct number list domain") from exc
        finally:
            pass

    @staticmethod
    def s_TextList() -> IImportFieldDomain:
        """Build a list-of-strings domain (user-flagged virtual input names); may be empty."""
        try:

            def read_name(item: object) -> str | None:
                """Return one text without outer blanks, or None."""
                try:
                    return item.strip() if isinstance(item, str) else None
                except Exception:
                    return None
                finally:
                    pass

            return ListDomain(read_name, ImportDomainMessages.TEXT_LIST_EXPECTED, may_be_empty=True)
        except Exception as exc:
            raise RuntimeError("Failed to construct text list domain") from exc
        finally:
            pass

    @staticmethod
    def s_Enumerated(members: tuple[object, ...]) -> IImportFieldDomain:
        """Build a discrete domain that rejects anything outside its member set."""
        try:
            return MemberDomain(members)
        except Exception as exc:
            raise RuntimeError("Failed to construct enumerated domain") from exc
        finally:
            pass

    @staticmethod
    def s_OfEnum(enum_class: type[Enum]) -> IImportFieldDomain:
        """Build a discrete domain whose members ARE the owning Enum's values."""
        try:
            return ImportFieldDomain.s_Enumerated(tuple(member.value for member in enum_class))
        except Exception as exc:
            raise RuntimeError("Failed to construct domain from Enum") from exc
        finally:
            pass

    @staticmethod
    def s_FromDefaultValue(default: object) -> IImportFieldDomain | None:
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
