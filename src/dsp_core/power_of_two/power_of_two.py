"""The size rule of every ring that wraps its index with a bit mask."""


class PowerOfTwo:
    """Rounds a buffer size up so that size - 1 is a valid index mask."""

    @staticmethod
    def s_AtLeast(count: int) -> int:
        """Return the smallest power of two that is not below count (1 for zero or less)."""
        try:
            return 1 << (max(1, count) - 1).bit_length()
        except Exception as exc:
            raise ValueError(f"No power of two for a size of {count!r}") from exc
        finally:
            pass
