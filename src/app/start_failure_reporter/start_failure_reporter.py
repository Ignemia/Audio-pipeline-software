"""Says which part of the app did not start, so it is not missed without a sign."""

from src.app.console_notice import ConsoleNotice
from src.app.launcher_constants import LauncherConstants


class StartFailureReporter:
    """Writes one error entry and one console line for a part that did not start."""

    @staticmethod
    def s_Check(started: bool, part: str) -> bool:
        """Return ``started``; report ``part`` when it is False."""
        try:
            if started:
                return True
            message = LauncherConstants.MSG_PART_NOT_STARTED.format(part=part)
            ConsoleNotice.s_Problem(message)
            return False
        except Exception:
            return False
        finally:
            pass
