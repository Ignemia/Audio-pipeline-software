"""The current time in UTC as text."""

from datetime import datetime, timezone


class UtcClock:
    """Reads the current time in UTC as text."""

    @staticmethod
    def s_NowIso() -> str:
        """Return current UTC ISO-8601 timestamp string."""
        try:
            return datetime.now(timezone.utc).isoformat()
        except Exception:
            return ""
        finally:
            pass
