"""Settable clock for simulations that run faster than real time."""


class VirtualClock:
    """Holds the simulated time in seconds; pass m_now as a service clock."""

    def __init__(self, start_s: float = 0.0) -> None:
        """Start at start_s seconds."""
        try:
            self.m_time_s: float = float(start_s)
        except Exception:
            raise
        finally:
            pass

    def m_set(self, time_s: float) -> float:
        """Move the clock to time_s and return it."""
        try:
            self.m_time_s = float(time_s)
            return self.m_time_s
        except Exception:
            raise
        finally:
            pass

    def m_now(self) -> float:
        """Return the simulated time in seconds."""
        try:
            return self.m_time_s
        except Exception:
            raise
        finally:
            pass
