"""A list whose items all have the same shape."""

from collections.abc import Callable

from src.config.i_import_field_domain import IImportFieldDomain


class ListDomain(IImportFieldDomain):
    """Accepts a list when every item of it is accepted."""

    def __init__(
        self,
        parse_item: Callable[[object], object | None],
        expected: str,
        may_be_empty: bool,
    ) -> None:
        """Keep how one item is read and the wording that asks for such a list."""
        try:
            self.__m_parse_item: Callable[[object], object | None] = parse_item
            self.__m_expected: str = expected
            self.__m_may_be_empty: bool = may_be_empty
        except Exception as exc:
            raise ValueError("Failed to initialize ListDomain") from exc
        finally:
            pass

    def m_parse(self, raw: object) -> object | None:
        """Return the read items, refusing the list for any item that cannot be read."""
        try:
            if not isinstance(raw, (list, tuple)) or not (raw or self.__m_may_be_empty):
                return None
            values: list[object] = []
            for item in raw:
                parsed = self.__m_parse_item(item)
                if parsed is None:
                    return None
                values.append(parsed)
            return values
        except Exception:
            return None
        finally:
            pass

    def m_describe_expected_type(self) -> str:
        """Ask for the list."""
        try:
            return self.__m_expected
        except Exception:
            return self.__m_expected
        finally:
            pass
