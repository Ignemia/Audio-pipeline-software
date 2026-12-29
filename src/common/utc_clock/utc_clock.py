"""The current time in UTC as text."""

from datetime import datetime, timezone


class UtcClock:
    """Reads the current time in UTC as text."""

    @staticmethod
    def s_NowIso(timespec: str = "auto") -> str:
        """Return the time now as ISO-8601 text; timespec is that of datetime.isoformat."""
        try:
            return datetime.now(timezone.utc).isoformat(timespec=timespec)
        except Exception:
            return ""
        finally:
            pass
