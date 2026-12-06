"""Deduplicating string table mapping unique symbols to dense integer indices."""


class StringInterner:
    """Interns strings to zero-based integer IDs in insertion order."""

    def __init__(self) -> None:
        """Initialize empty lookup dict and backing string list."""
        try:
            self.__m_index_by_val: dict[str, int] = {}
            self.__m_values: list[str] = []
        except Exception:
            raise
        finally:
            pass

    def m_intern(self, value: str) -> int:
        """Return integer ID for value, appending if unseen."""
        try:
            existing = self.__m_index_by_val.get(value)
            if existing is not None:
                return existing
            idx = len(self.__m_values)
            self.__m_index_by_val[value] = idx
            self.__m_values.append(value)
            return idx
        except Exception:
            raise
        finally:
            pass

    def m_values(self) -> list[str]:
        """Return ordered copy of all interned strings."""
        try:
            return list(self.__m_values)
        except Exception:
            return []
        finally:
            pass
