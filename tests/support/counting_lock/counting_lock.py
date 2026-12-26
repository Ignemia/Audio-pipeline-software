"""Lock stand-in that counts how often it is taken."""


class CountingLock:
    """Context manager that records every acquisition (no real locking)."""

    def __init__(self) -> None:
        """Start with no acquisitions."""
        try:
            self.m_acquired: int = 0
        except Exception:
            raise
        finally:
            pass

    def __enter__(self) -> "CountingLock":
        """Count one acquisition."""
        try:
            self.m_acquired += 1
            return self
        except Exception:
            raise
        finally:
            pass

    def __exit__(self, *exc_info: object) -> bool:
        """Never swallow an exception."""
        try:
            _ = exc_info
            return False
        except Exception:
            return False
        finally:
            pass
