"""Single-producer / single-consumer mailbox holding the latest (value, sequence) pair."""


class LatestValueSlot:
    """Latest-wins (p, seq) slot; reads are never torn.

    Python: the pair is one immutable tuple swapped by a single reference store, which is
    atomic under the interpreter. Rust port: seqlock over two atomics (value bits, seq).
    """

    def __init__(self) -> None:
        """Start at (0.0, 0): no decision published yet."""
        try:
            self.__m_value: tuple[float, int] = (0.0, 0)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LatestValueSlot") from exc
        finally:
            pass

    def m_publish(self, value: float, seq: int) -> bool:
        """Producer: replace the pair atomically."""
        try:
            self.__m_value = (float(value), seq)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_read(self) -> tuple[float, int]:
        """Consumer: return the latest consistent (value, seq) pair."""
        try:
            return self.__m_value
        except Exception:
            return (0.0, 0)
        finally:
            pass

    def m_reset(self) -> bool:
        """Return to (0.0, 0)."""
        try:
            self.__m_value = (0.0, 0)
            return True
        except Exception:
            return False
        finally:
            pass
