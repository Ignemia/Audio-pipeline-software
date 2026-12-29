"""One member of a list of values."""

from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_domain_messages import ImportDomainMessages
from src.config.numeric_clamp_helper import NumericClampHelper


class MemberDomain(IImportFieldDomain):
    """Rejects anything outside its member set."""

    def __init__(self, members: tuple[object, ...]) -> None:
        """Keep the members; they are all texts or all whole numbers."""
        try:
            self.__m_members: tuple[object, ...] = tuple(members)
        except Exception as exc:
            raise ValueError("Failed to initialize MemberDomain") from exc
        finally:
            pass

    def m_parse(self, raw: object) -> object | None:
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

    def m_describe_expected_type(self) -> str:
        """Ask for one of the supported values."""
        try:
            return ImportDomainMessages.ENUM_EXPECTED
        except Exception:
            return ImportDomainMessages.ENUM_EXPECTED
        finally:
            pass

    def m_is_enumerated(self) -> bool:
        """Return True: membership defines the domain."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_describe_bounds(self) -> str:
        """Return the members as they are shown in a report reason."""
        try:
            return ImportDomainMessages.MEMBER_JOINER.join(
                str(member) for member in self.__m_members
            )
        except Exception:
            return ImportDomainMessages.UNBOUNDED_TEMPLATE
        finally:
            pass
